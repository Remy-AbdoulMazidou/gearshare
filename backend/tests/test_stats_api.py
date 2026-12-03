from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, Reservation, User


def _ajouter_reservation(
    db: Session,
    *,
    item_id: int,
    borrower_id: int,
    statut: str,
    date_debut: date,
    duree: int = 1,
) -> Reservation:
    reservation = Reservation(
        item_id=item_id,
        borrower_id=borrower_id,
        date_debut=date_debut,
        date_fin=date_debut + timedelta(days=duree),
        statut=statut,
    )
    db.add(reservation)
    db.flush()
    return reservation


def _creer_objet(db: Session, owner: User, titre: str) -> Item:
    item = Item(
        owner_id=owner.id,
        titre=titre,
        tarif_jour=Decimal("10.50"),
    )
    db.add(item)
    db.flush()
    return item


def test_stats_ac_01_7_aucun_objet(
    client_alice: TestClient,
) -> None:
    response = client_alice.get("/stats")

    assert response.status_code == 200
    assert response.json() == {
        "objets": [],
        "total": {
            "demandes": 0,
            "en_attente": 0,
            "acceptees": 0,
            "refusees": 0,
            "annulees": 0,
            "jours": 0,
            "revenu": "0.00",
            "taux_acceptation": None,
        },
    }


def test_stats_ac_01_8_visiteur_renvoie_401(
    raw_client: TestClient,
) -> None:
    response = raw_client.get("/stats")

    assert response.status_code == 401


def test_stats_ac_01_9_objets_d_un_autre_preteur_absents(
    db: Session,
    client_alice: TestClient,
    alice: User,
    bob: User,
    third_user: User,
    objets_alice: list[Item],
) -> None:
    objet_bob = _creer_objet(db, bob, "Objet de Bob")
    _ajouter_reservation(
        db,
        item_id=objet_bob.id,
        borrower_id=alice.id,
        statut="en_attente",
        date_debut=date(2026, 12, 1),
    )
    _ajouter_reservation(
        db,
        item_id=objet_bob.id,
        borrower_id=third_user.id,
        statut="active",
        date_debut=date(2027, 1, 1),
        duree=5,
    )

    response = client_alice.get("/stats")

    assert response.status_code == 200
    contenu = response.json()
    assert [objet["item_id"] for objet in contenu["objets"]] == [
        item.id for item in objets_alice[1:] + objets_alice[:1]
    ]
    assert all(objet["demandes"] == 0 for objet in contenu["objets"])
    assert contenu["total"]["demandes"] == 0
    assert contenu["total"]["acceptees"] == 0
    assert contenu["total"]["revenu"] == "0.00"


def test_stats_ac_01_9_parametre_owner_id_ignore(
    db: Session,
    client_alice: TestClient,
    alice: User,
    bob: User,
    objets_alice: list[Item],
) -> None:
    objet_bob = _creer_objet(db, bob, "Objet de Bob")

    response = client_alice.get("/stats", params={"owner_id": bob.id})

    assert response.status_code == 200
    assert [objet["item_id"] for objet in response.json()["objets"]] == [
        objet.id for objet in objets_alice[1:] + objets_alice[:1]
    ]
    assert objet_bob.id not in [
        objet["item_id"] for objet in response.json()["objets"]
    ]


def test_stats_ac_01_5_revenu_json_est_une_chaine_decimal(
    db: Session,
    client_alice: TestClient,
    alice: User,
    bob: User,
    objets_alice: list[Item],
) -> None:
    objet_avec_revenu = objets_alice[1]
    _ajouter_reservation(
        db,
        item_id=objet_avec_revenu.id,
        borrower_id=bob.id,
        statut="active",
        date_debut=date(2027, 1, 1),
        duree=10,
    )

    response = client_alice.get("/stats")

    assert response.status_code == 200
    contenu: dict[str, Any] = response.json()
    revenus = {
        objet["item_id"]: objet["revenu"]
        for objet in contenu["objets"]
    }
    assert revenus[objet_avec_revenu.id] == "105.00"
    assert revenus[objets_alice[0].id] == "0.00"
    assert contenu["total"]["revenu"] == "105.00"
