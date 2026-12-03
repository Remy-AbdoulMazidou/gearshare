from datetime import date
from typing import Any
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflitMetier, RessourceIntrouvable
from app.models import Item, Reservation, User
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import ReservationCreate
from app.services import reservation as reservation_service
from app.services.reservation import ReservationService

# Cas nominaux


def test_ac_01_1_demande_creee_en_attente_renvoie_201(
    client_bob: TestClient, item_velo: dict[str, Any], bob: User
) -> None:
    response = client_bob.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    })

    assert response.status_code == 201
    assert response.json()["item_id"] == item_velo["id"]
    assert response.json()["borrower_id"] == bob.id
    assert response.json()["statut"] == "en_attente"


def test_ac_01_2_demande_sans_authentification_renvoie_401(
    raw_client: TestClient, item_velo: dict[str, Any]
) -> None:
    response = raw_client.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    })

    assert response.status_code == 401


def test_ac_01_3_demande_sur_objet_inexistant_renvoie_404(
    client_bob: TestClient,
) -> None:
    response = client_bob.post("/reservations", json={
        "item_id": 999,
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    })

    assert response.status_code == 404


def test_ac_01_4_demande_sur_objet_indisponible_renvoie_409(
    db: Session,
    client_bob: TestClient,
    item_velo: dict[str, Any],
) -> None:
    item = db.get(Item, item_velo["id"])
    assert item is not None
    item.disponible = False
    db.flush()

    response = client_bob.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    })

    assert response.status_code == 409


def test_ac_01_5_demande_sur_son_propre_objet_renvoie_403(
    client_alice: TestClient, item_velo: dict[str, Any]
) -> None:
    response = client_alice.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    })

    assert response.status_code == 403


@pytest.mark.parametrize(
    ("date_debut", "date_fin"),
    [
        ("2026-10-05", "2026-10-01"),
        ("2026-10-01", "2026-10-01"),
    ],
)
def test_ac_01_6_dates_fin_inferieure_ou_egale_au_debut_renvoie_422(
    client_bob: TestClient,
    item_velo: dict[str, Any],
    date_debut: str,
    date_fin: str,
) -> None:
    response = client_bob.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": date_debut, "date_fin": date_fin,
    })

    assert response.status_code == 422


def test_ac_01_7_demande_chevauchant_reservation_active_renvoie_409(
    db: Session,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    third_user: User,
) -> None:
    db.add(Reservation(
        item_id=item_velo["id"],
        borrower_id=third_user.id,
        date_debut=date(2026, 10, 1),
        date_fin=date(2026, 10, 5),
        statut="active",
    ))
    db.flush()

    response = client_bob.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-03", "date_fin": "2026-10-07",
    })

    assert response.status_code == 409


def test_ac_01_8_seconde_demande_en_attente_chevauchante_renvoie_409(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> None:
    payload = {
        "item_id": item_velo["id"],
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    }
    premiere = client_bob.post("/reservations", json=payload)
    seconde = client_bob.post("/reservations", json={
        **payload,
        "date_debut": "2026-10-03", "date_fin": "2026-10-07",
    })

    assert premiere.status_code == 201
    assert seconde.status_code == 409


def test_ac_02_1_acceptation_transforme_demande_en_reservation_active(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    bob: User,
    third_user: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)
    autre_demande = _create_pending_reservation(
        db, item_velo["id"], third_user.id
    )

    response = client_alice.post(
        f"/reservations/{demande.id}/accepter"
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "active"
    db.refresh(autre_demande)
    assert autre_demande.statut == "en_attente"


def test_ac_02_2_acceptation_sans_authentification_renvoie_401(
    raw_client: TestClient,
) -> None:
    response = raw_client.post("/reservations/1/accepter")

    assert response.status_code == 401


def test_ac_02_3_acceptation_demande_inexistante_renvoie_404(
    client_alice: TestClient,
) -> None:
    response = client_alice.post("/reservations/999/accepter")

    assert response.status_code == 404


def test_ac_02_4_acceptation_par_un_non_proprietaire_renvoie_403(
    db: Session,
    client_bob: TestClient,
    client_charlie: TestClient,
    item_velo: dict[str, Any],
    third_user: User,
) -> None:
    demande = _create_pending_reservation(
        db, item_velo["id"], third_user.id
    )

    response = client_bob.post(
        f"/reservations/{demande.id}/accepter"
    )
    assert response.status_code == 403

    response = client_charlie.post(
        f"/reservations/{demande.id}/accepter"
    )
    assert response.status_code == 403


@pytest.mark.parametrize("statut", ["active", "refusee", "annulee"])
def test_ac_02_5_acceptation_demande_deja_traitee_renvoie_409(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    bob: User,
    statut: str,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)
    demande.statut = statut
    db.flush()

    response = client_alice.post(
        f"/reservations/{demande.id}/accepter"
    )

    assert response.status_code == 409


def test_ac_02_6_acceptation_sur_creneau_devenu_occupe_renvoie_409(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    third_user: User,
    reservation_active: dict[str, Any],
) -> None:
    demande = _create_pending_reservation(
        db, item_velo["id"], third_user.id,
        date(2026, 10, 3), date(2026, 10, 7),
    )

    response = client_alice.post(
        f"/reservations/{demande.id}/accepter"
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Le créneau demandé est déjà réservé"
    }
    db.refresh(demande)
    assert demande.statut == "en_attente"


def test_ac_02_6_acceptation_concurrente_renvoie_409(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    third_user: User,
    reservation_active: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    demande = _create_pending_reservation(
        db, item_velo["id"], third_user.id,
        date(2026, 10, 3), date(2026, 10, 7),
    )
    monkeypatch.setattr(
        ReservationRepository,
        "has_active_overlap",
        lambda self, item_id, date_debut, date_fin: False,
    )

    response = client_alice.post(
        f"/reservations/{demande.id}/accepter"
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Le créneau demandé est déjà réservé"
    }
    db.refresh(demande)
    assert demande.statut == "en_attente"


def test_ac_03_1_refus_demande_attente_renvoie_statut_refusee(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)

    response = client_alice.post(
        f"/reservations/{demande.id}/refuser"
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "refusee"
    db.refresh(demande)
    assert db.get(Reservation, demande.id) is not None
    assert demande.statut == "refusee"


def test_ac_03_2_refus_sans_authentification_renvoie_401(
    raw_client: TestClient,
) -> None:
    response = raw_client.post("/reservations/1/refuser")

    assert response.status_code == 401


def test_ac_03_3_refus_demande_inexistante_renvoie_404(
    client_alice: TestClient,
) -> None:
    response = client_alice.post("/reservations/999/refuser")

    assert response.status_code == 404


def test_ac_03_4_refus_par_un_non_proprietaire_renvoie_403(
    db: Session,
    client_bob: TestClient,
    client_charlie: TestClient,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)

    response = client_charlie.post(
        f"/reservations/{demande.id}/refuser"
    )
    assert response.status_code == 403

    response = client_bob.post(
        f"/reservations/{demande.id}/refuser"
    )
    assert response.status_code == 403


@pytest.mark.parametrize("statut", ["active", "refusee", "annulee"])
def test_ac_03_5_refus_demande_deja_traitee_renvoie_409(
    db: Session,
    client_alice: TestClient,
    item_velo: dict[str, Any],
    bob: User,
    statut: str,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)
    demande.statut = statut
    db.flush()

    response = client_alice.post(
        f"/reservations/{demande.id}/refuser"
    )

    assert response.status_code == 409


def test_ac_04_1_retrait_demande_attente_renvoie_statut_annulee(
    db: Session,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)

    response = client_bob.post(
        f"/reservations/{demande.id}/retirer"
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    db.refresh(demande)
    assert db.get(Reservation, demande.id) is demande
    assert demande.statut == "annulee"


def test_ac_04_2_retrait_sans_authentification_renvoie_401(
    raw_client: TestClient,
) -> None:
    response = raw_client.post("/reservations/1/retirer")

    assert response.status_code == 401


def test_ac_04_3_retrait_demande_inexistante_renvoie_404(
    client_bob: TestClient,
) -> None:
    response = client_bob.post("/reservations/999/retirer")

    assert response.status_code == 404


def test_ac_04_4_retrait_par_un_autre_emprunteur_renvoie_403(
    db: Session,
    client_alice: TestClient,
    client_charlie: TestClient,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)

    response = client_charlie.post(
        f"/reservations/{demande.id}/retirer"
    )
    assert response.status_code == 403

    response = client_alice.post(
        f"/reservations/{demande.id}/retirer"
    )
    assert response.status_code == 403


@pytest.mark.parametrize("statut", ["active", "refusee", "annulee"])
def test_ac_04_5_retrait_demande_deja_traitee_renvoie_409(
    db: Session,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    bob: User,
    statut: str,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)
    demande.statut = statut
    db.flush()

    response = client_bob.post(
        f"/reservations/{demande.id}/retirer"
    )

    assert response.status_code == 409


def test_annuler_une_demande_en_attente_renvoie_409(
    db: Session,
    client_bob: TestClient,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)

    response = client_bob.post(
        f"/reservations/{demande.id}/annuler"
    )

    assert response.status_code == 409
    db.refresh(demande)
    assert demande.statut == "en_attente"


def test_ac_01_9_demandes_de_deux_emprunteurs_sur_meme_creneau_reste_en_attente(
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
    third_user: User,
) -> None:
    service = _reservation_service(db)
    demandes = [
        service.create(
            ReservationCreate(
                item_id=item_velo["id"],
                date_debut=date(2026, 10, 1),
                date_fin=date(2026, 10, 5),
            ),
            emprunteur,
        )
        for emprunteur in (bob, third_user)
    ]

    assert [demande.statut for demande in demandes] == ["en_attente", "en_attente"]


@pytest.mark.parametrize(
    ("client_fixture", "status_code"),
    [("raw_client", 401), ("client_alice", 403), ("client_bob", 201)],
)
def test_matrice_creation_reservation(
    request: pytest.FixtureRequest,
    client_fixture: str,
    status_code: int,
    item_velo: dict[str, Any],
) -> None:
    test_client = request.getfixturevalue(client_fixture)
    response = test_client.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-11-01", "date_fin": "2026-11-05",
    })

    assert response.status_code == status_code


def test_lire_reservation_existante_renvoie_200(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.get(f"/reservations/{reservation_active['id']}")

    assert response.status_code == 200
    assert response.json() == {
        **reservation_active,
        "borrower_display_name": "Bob",
    }


# Validation


@pytest.mark.parametrize(
    ("date_debut", "date_fin"),
    [
        ("2026-10-05", "2026-10-01"),  # inversées
        ("2026-10-01", "2026-10-01"),  # égales
    ],
)
def test_creer_reservation_avec_dates_invalides_renvoie_422(
    client: TestClient, item_velo: dict[str, Any],
    date_debut: str, date_fin: str
) -> None:
    response = client.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": date_debut, "date_fin": date_fin,
    })

    assert response.status_code == 422
    erreur = response.json()["detail"][0]
    # La règle croise deux champs : le model_validator la rattache au corps entier,
    # pas à un champ. loc vaut donc ["body"], et loc[-1] ne désignerait rien de précis.
    assert erreur["loc"] == ["body"]
    # On vérifie un mot de notre propre message, pas le préfixe ajouté par Pydantic.
    assert "date_fin" in erreur["msg"]


@pytest.mark.parametrize(
    ("payload", "champ_en_erreur"),
    [
        ({"item_id": 0, "date_debut": "2026-10-01", "date_fin": "2026-10-05"}, "item_id"),
        (
            {"item_id": 1, "date_debut": "2026-10-01", "date_fin": "2026-10-05",
             "statut": "annulee"},
            "statut",
        ),
    ],
)
def test_creer_reservation_avec_champ_invalide_renvoie_422(
    client: TestClient, payload: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client.post("/reservations", json=payload)

    assert response.status_code == 422
    champs = [erreur["loc"][-1] for erreur in response.json()["detail"]]
    assert champ_en_erreur in champs


def test_lister_reservations_avec_limit_101_renvoie_422(client: TestClient) -> None:
    response = client.get("/reservations", params={"limit": 101})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "limit"


# Filtre


def test_filtre_item_id_ne_garde_que_les_reservations_de_cet_item(
    client: TestClient,
    reservation_active: dict[str, Any],
    alice: User,
    bob: User,
) -> None:
    # Given : une réservation sur le vélo (fixture) et une sur un second item.
    tente = client.post("/items", json={
        "titre": "Tente 2 places", "tarif_jour": 12,
    }).json()
    client.post("/reservations", json={
        "item_id": tente["id"],
        "date_debut": "2026-10-01", "date_fin": "2026-10-05",
    })

    # When : on filtre sur le vélo.
    response = client.get("/reservations", params={"item_id": reservation_active["item_id"]})

    # Then : seule la réservation du vélo est renvoyée.
    assert response.status_code == 200
    assert [reservation["id"] for reservation in response.json()] == [reservation_active["id"]]


def test_ac_05_1_proprietaire_voit_toutes_les_demandes_de_son_objet(
    client_alice: TestClient,
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
    third_user: User,
) -> None:
    statuts = ["en_attente", "active", "refusee", "annulee", "terminee"]
    for index, statut in enumerate(statuts):
        reservation = Reservation(
            item_id=item_velo["id"],
            borrower_id=bob.id if index % 2 == 0 else third_user.id,
            date_debut=date(2027, 1 + index * 2, 1),
            date_fin=date(2027, 1 + index * 2, 5),
            statut=statut,
        )
        db.add(reservation)
    db.flush()

    requetes: list[str] = []

    def compter_requete(conn, cursor, statement, parameters, context, executemany):
        requetes.append(statement)

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", compter_requete)
    try:
        response = client_alice.get(
            "/reservations", params={"item_id": item_velo["id"]}
        )
    finally:
        event.remove(connection, "before_cursor_execute", compter_requete)

    assert response.status_code == 200
    assert [row["statut"] for row in response.json()] == statuts
    assert all(row["borrower_id"] is not None for row in response.json())
    assert all(row["borrower_display_name"] is not None for row in response.json())
    assert len(requetes) == 1


def test_ac_05_2_emprunteur_voit_uniquement_ses_demandes(
    client_bob: TestClient,
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
    third_user: User,
) -> None:
    own = _create_pending_reservation(db, item_velo["id"], bob.id)
    _create_pending_reservation(
        db, item_velo["id"], third_user.id,
        date(2026, 10, 10), date(2026, 10, 15),
    )

    response = client_bob.get("/reservations", params={"item_id": item_velo["id"]})

    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [own.id]
    assert response.json()[0]["borrower_id"] == bob.id
    assert response.json()[0]["borrower_display_name"] is None


def test_ac_05_3_tiers_ne_voit_aucune_demande_privee(
    client_charlie: TestClient,
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    _create_pending_reservation(db, item_velo["id"], bob.id)
    active = Reservation(
        item_id=item_velo["id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 10),
        date_fin=date(2026, 10, 15),
        statut="active",
    )
    db.add(active)
    db.flush()

    response = client_charlie.get(
        "/reservations",
        params={"item_id": item_velo["id"], "limit": 1},
    )

    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [active.id]
    assert response.json()[0]["borrower_id"] is None


def test_ac_05_4_visiteur_ne_voit_que_les_reservations_actives(
    raw_client: TestClient,
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
    third_user: User,
) -> None:
    active = Reservation(
        item_id=item_velo["id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 1),
        date_fin=date(2026, 10, 5),
        statut="active",
    )
    pending = Reservation(
        item_id=item_velo["id"],
        borrower_id=third_user.id,
        date_debut=date(2026, 10, 10),
        date_fin=date(2026, 10, 15),
        statut="en_attente",
    )
    db.add_all([active, pending])
    db.flush()

    response = raw_client.get("/reservations", params={"item_id": item_velo["id"]})

    assert response.status_code == 200
    assert [row["id"] for row in response.json()] == [active.id]
    assert response.json()[0]["borrower_id"] is None
    assert response.json()[0]["borrower_display_name"] is None


def test_ac_05_5_proprietaire_recoit_nom_affichage_emprunteur(
    client_alice: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_alice.get("/reservations", params={
        "item_id": reservation_active["item_id"],
    })

    assert response.status_code == 200
    assert response.json()[0]["borrower_display_name"] == "Bob"


def test_tiers_ne_peut_pas_lire_une_demande_en_attente(
    client_charlie: TestClient,
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = _create_pending_reservation(db, item_velo["id"], bob.id)

    response = client_charlie.get(f"/reservations/{demande.id}")

    assert response.status_code == 404


def test_visiteur_ne_recoit_pas_le_borrower_id_d_une_reservation_active(
    raw_client: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = raw_client.get(
        "/reservations", params={"item_id": reservation_active["item_id"]}
    )

    assert response.status_code == 200
    assert response.json()[0]["borrower_id"] is None


def test_liste_reservations_avec_jeton_invalide_renvoie_401(
    raw_client: TestClient,
) -> None:
    response = raw_client.get(
        "/reservations", headers={"Authorization": "Bearer token-invalide"}
    )

    assert response.status_code == 401


# Ressource absente


def test_lire_reservation_inexistante_renvoie_404(client: TestClient) -> None:
    response = client.get("/reservations/999")

    assert response.status_code == 404


def test_annuler_reservation_inexistante_renvoie_404(client: TestClient) -> None:
    response = client.post("/reservations/999/annuler")

    assert response.status_code == 404


# Annulation


@pytest.mark.parametrize(
    ("client_fixture", "status_code"),
    [
        ("raw_client", 401),
        ("client_alice", 200),
        ("client_bob", 200),
        ("client_charlie", 403),
    ],
)
def test_matrice_annulation_reservation(
    request: pytest.FixtureRequest,
    client_fixture: str,
    status_code: int,
    reservation_active: dict[str, Any],
) -> None:
    test_client = request.getfixturevalue(client_fixture)
    response = test_client.post(
        f"/reservations/{reservation_active['id']}/annuler"
    )

    assert response.status_code == status_code
    if status_code == 200:
        assert response.json()["statut"] == "annulee"


def test_un_tiers_ne_peut_pas_annuler_une_reservation(
    client_bob: TestClient,
    client_charlie: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_charlie.post(
        f"/reservations/{reservation_active['id']}/annuler"
    )

    assert response.status_code == 403
    assert client_bob.get(
        f"/reservations/{reservation_active['id']}"
    ).json()["statut"] == "active"


def test_emprunteur_et_proprietaire_peuvent_annuler_une_reservation(
    db: Session,
    client_alice: TestClient,
    client_bob: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_bob.post(
        f"/reservations/{reservation_active['id']}/annuler"
    )
    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"

    second_reservation = Reservation(
        item_id=reservation_active["item_id"],
        borrower_id=reservation_active["borrower_id"],
        date_debut=date(2026, 10, 10),
        date_fin=date(2026, 10, 15),
        statut="active",
    )
    db.add(second_reservation)
    db.flush()
    response = client_alice.post(
        f"/reservations/{second_reservation.id}/annuler"
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_annuler_reservation_deja_annulee_renvoie_409(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    # Given : la réservation a déjà été annulée.
    reservation_id = reservation_active["id"]
    client.post(f"/reservations/{reservation_id}/annuler")

    # When : on demande une seconde annulation.
    response = client.post(f"/reservations/{reservation_id}/annuler")

    # Then : l'API refuse avec un conflit, et la réservation reste annulée.
    assert response.status_code == 409
    assert client.get(f"/reservations/{reservation_id}").json()["statut"] == "annulee"


def test_patch_reservation_active_renvoie_200_avec_statut_annulee(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "annulee"}
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"


def test_patch_reservation_inexistante_renvoie_404(client: TestClient) -> None:
    response = client.patch("/reservations/999", json={"statut": "annulee"})

    assert response.status_code == 404


def test_patch_reservation_deja_annulee_renvoie_409(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    reservation_id = reservation_active["id"]
    client.post(f"/reservations/{reservation_id}/annuler")

    response = client.patch(
        f"/reservations/{reservation_id}", json={"statut": "annulee"}
    )

    assert response.status_code == 409


def test_patch_reservation_avec_statut_invalide_renvoie_422(
    client: TestClient, reservation_active: dict[str, Any]
) -> None:
    response = client.patch(
        f"/reservations/{reservation_active['id']}", json={"statut": "active"}
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "statut"


# Notification


def test_annulation_envoie_une_notification(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, reservation_active: dict[str, Any]
) -> None:
    notifier = Mock()
    monkeypatch.setattr(
        reservation_service, "envoyer_notification_annulation", notifier
    )

    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    assert response.status_code == 200
    notifier.assert_called_once_with(reservation_id=reservation_active["id"])


@pytest.mark.parametrize(
    "erreur",
    [ConnectionError("serveur mail injoignable"), TimeoutError("délai dépassé")],
    ids=["connexion", "delai"],
)
def test_annulation_reussit_meme_si_la_notification_echoue(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    reservation_active: dict[str, Any],
    erreur: Exception,
) -> None:
    # Given : la notification échoue.
    notifier = Mock(side_effect=erreur)
    monkeypatch.setattr(
        reservation_service, "envoyer_notification_annulation", notifier
    )

    # When : on annule la réservation.
    response = client.post(f"/reservations/{reservation_active['id']}/annuler")

    # Then : l'annulation est acquise malgré l'échec.
    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    notifier.assert_called_once()


@pytest.mark.parametrize(
    ("date_debut", "date_fin", "conflit"),
    [
        (date(2026, 10, 1), date(2026, 10, 10), False),
        (date(2026, 10, 20), date(2026, 10, 30), False),
        (date(2026, 10, 5), date(2026, 10, 12), True),
        (date(2026, 10, 18), date(2026, 10, 25), True),
        (date(2026, 9, 1), date(2026, 11, 1), True),
    ],
    ids=["avant", "apres", "partiel_debut", "partiel_fin", "englobant"],
)
def test_service_refuse_les_chevauchements_et_accepte_les_autres(
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
    date_debut: date,
    date_fin: date,
    conflit: bool,
) -> None:
    service = ReservationService(
        ReservationRepository(db), ItemRepository(db)
    )
    service.create(ReservationCreate(
        item_id=item_velo["id"],
        date_debut=date(2026, 10, 10), date_fin=date(2026, 10, 20),
    ), bob)

    payload = ReservationCreate(
        item_id=item_velo["id"],
        date_debut=date_debut, date_fin=date_fin,
    )
    if conflit:
        with pytest.raises(ConflitMetier):
            service.create(payload, bob)
    else:
        assert service.create(payload, bob).date_debut == date_debut


def _reservation_service(db: Session) -> ReservationService:
    return ReservationService(
        ReservationRepository(db), ItemRepository(db)
    )


def _create_pending_reservation(
    db: Session,
    item_id: int,
    borrower_id: int,
    date_debut: date = date(2026, 10, 1),
    date_fin: date = date(2026, 10, 5),
) -> Reservation:
    demande = Reservation(
        item_id=item_id,
        borrower_id=borrower_id,
        date_debut=date_debut,
        date_fin=date_fin,
        statut="en_attente",
    )
    db.add(demande)
    db.flush()
    return demande


def test_service_refuse_un_item_inexistant(
    db: Session, bob: User
) -> None:
    with pytest.raises(RessourceIntrouvable, match="Item 999 introuvable"):
        _reservation_service(db).create(ReservationCreate(
            item_id=999,
            date_debut=date(2026, 12, 1), date_fin=date(2026, 12, 5),
        ), bob)


def test_service_refuse_un_item_indisponible(
    db: Session, item_velo: dict[str, Any], bob: User
) -> None:
    item = db.get(Item, item_velo["id"])
    assert item is not None
    item.disponible = False

    with pytest.raises(ConflitMetier, match="indisponible"):
        _reservation_service(db).create(ReservationCreate(
            item_id=item.id,
            date_debut=date(2026, 12, 1), date_fin=date(2026, 12, 5),
        ), bob)


def test_service_refuse_annulation_d_une_reservation_non_active(
    db: Session, item_velo: dict[str, Any], bob: User
) -> None:
    service = _reservation_service(db)
    reservation = Reservation(
        item_id=item_velo["id"],
        borrower_id=bob.id,
        date_debut=date(2026, 12, 1), date_fin=date(2026, 12, 5),
        statut="active",
    )
    db.add(reservation)
    db.flush()
    service.cancel(reservation.id, bob)

    with pytest.raises(ConflitMetier, match="non active"):
        service.cancel(reservation.id, bob)


# Contrainte EXCLUDE en base


def test_ac_02_6_base_refuse_deux_reservations_actives_chevauchantes(
    db: Session,
    reservation_active: dict[str, Any],
    bob: User,
) -> None:
    reservation = Reservation(
        item_id=reservation_active["item_id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 3),
        date_fin=date(2026, 10, 7),
    )

    with pytest.raises(IntegrityError, match="reservations_active_no_overlap"):
        with db.begin_nested():
            db.add(reservation)
            db.flush()


def test_ac_01_8_base_refuse_une_demande_attente_chevauchante_du_meme_emprunteur(
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
) -> None:
    demande = Reservation(
        item_id=item_velo["id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 1),
        date_fin=date(2026, 10, 5),
        statut="en_attente",
    )
    db.add(demande)
    db.flush()

    demande_chevauchante = Reservation(
        item_id=item_velo["id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 3),
        date_fin=date(2026, 10, 7),
        statut="en_attente",
    )
    with pytest.raises(IntegrityError, match="reservations_pending_no_overlap"):
        with db.begin_nested():
            db.add(demande_chevauchante)
            db.flush()


def test_ac_01_9_base_accepte_plusieurs_demandes_sur_meme_creneau(
    db: Session,
    item_velo: dict[str, Any],
    bob: User,
    third_user: User,
) -> None:
    demandes = [
        Reservation(
            item_id=item_velo["id"],
            borrower_id=emprunteur.id,
            date_debut=date(2026, 10, 1),
            date_fin=date(2026, 10, 5),
            statut="en_attente",
        )
        for emprunteur in (bob, third_user)
    ]
    db.add_all(demandes)
    db.flush()

    assert [demande.statut for demande in demandes] == ["en_attente", "en_attente"]


def test_ac_02_6_base_accepte_une_demande_apres_prise_du_creneau(
    db: Session,
    reservation_active: dict[str, Any],
    bob: User,
) -> None:
    demande = Reservation(
        item_id=reservation_active["item_id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 3),
        date_fin=date(2026, 10, 7),
        statut="en_attente",
    )
    db.add(demande)
    db.flush()

    assert demande.statut == "en_attente"


def test_base_accepte_un_chevauchement_apres_annulation(
    db: Session,
    reservation_active: dict[str, Any],
    bob: User,
) -> None:
    active = db.get(Reservation, reservation_active["id"])
    assert active is not None
    active.statut = "annulee"

    reservation = Reservation(
        item_id=reservation_active["item_id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 3),
        date_fin=date(2026, 10, 7),
    )
    with db.begin_nested():
        db.add(reservation)
        db.flush()

    assert reservation.id is not None


def test_base_accepte_une_reservation_jointive(
    db: Session,
    reservation_active: dict[str, Any],
    bob: User,
) -> None:
    reservation = Reservation(
        item_id=reservation_active["item_id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 5),
        date_fin=date(2026, 10, 8),
    )
    with db.begin_nested():
        db.add(reservation)
        db.flush()

    assert reservation.id is not None


def test_ac_01_8_course_simulee_renvoie_409(
    client_bob: TestClient,
    item_velo: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    premiere_demande = client_bob.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-01",
        "date_fin": "2026-10-05",
    })
    assert premiere_demande.status_code == 201

    monkeypatch.setattr(
        ReservationRepository,
        "has_pending_overlap",
        lambda self, item_id, borrower_id, date_debut, date_fin: False,
    )

    response = client_bob.post("/reservations", json={
        "item_id": item_velo["id"],
        "date_debut": "2026-10-03",
        "date_fin": "2026-10-07",
    })

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Une demande en attente chevauche déjà ce créneau"
    }
    reservations = client_bob.get(
        "/reservations", params={"item_id": item_velo["id"]}
    )
    assert reservations.status_code == 200
    assert len(reservations.json()) == 1


def test_ac_01_1_cloture_reservation_active_terminee(
    client_alice: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_alice.post(
        f"/reservations/{reservation_active['id']}/cloturer"
    )

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"


def test_ac_01_2_cloture_sans_authentification_renvoie_401(
    raw_client: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = raw_client.post(
        f"/reservations/{reservation_active['id']}/cloturer"
    )

    assert response.status_code == 401


def test_ac_01_3_cloture_par_un_non_proprietaire_renvoie_403(
    client_bob: TestClient,
    reservation_active: dict[str, Any],
) -> None:
    response = client_bob.post(
        f"/reservations/{reservation_active['id']}/cloturer"
    )

    assert response.status_code == 403
    assert client_bob.get(
        f"/reservations/{reservation_active['id']}"
    ).json()["statut"] == "active"


def test_ac_01_4_cloture_reservation_inexistante_renvoie_404(
    client_alice: TestClient,
) -> None:
    response = client_alice.post("/reservations/999/cloturer")

    assert response.status_code == 404


@pytest.mark.parametrize("statut", ["terminee", "annulee"])
def test_ac_01_5_cloture_reservation_terminee_ou_annulee_renvoie_409(
    client_alice: TestClient,
    reservation_active: dict[str, Any],
    db: Session,
    statut: str,
) -> None:
    reservation = db.get(Reservation, reservation_active["id"])
    assert reservation is not None
    reservation.statut = statut
    db.flush()

    response = client_alice.post(
        f"/reservations/{reservation_active['id']}/cloturer"
    )

    assert response.status_code == 409
