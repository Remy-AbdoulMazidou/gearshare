from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, User


def _ajouter(db: Session, alice: User, titre: str) -> Item:
    item = Item(owner_id=alice.id, titre=titre, tarif_jour=Decimal("5"))
    db.add(item)
    db.flush()
    return item


def _ajouter_45(db: Session, alice: User) -> None:
    for numero in range(1, 46):
        _ajouter(db, alice, f"Objet {numero}")


def _erreur(response) -> dict:
    assert response.status_code == 422
    return response.json()["detail"][0]


def test_recherche_ac_01_6_visiteur_obtient_les_memes_resultats(
    db: Session, alice: User, raw_client: TestClient, client_alice: TestClient
) -> None:
    _ajouter(db, alice, "Vélo de ville")
    _ajouter(db, alice, "Vélo électrique")
    _ajouter(db, alice, "Perceuse")

    visiteur = raw_client.get("/items", params={"q": "velo"})
    connecte = client_alice.get("/items", params={"q": "velo"})

    assert visiteur.status_code == 200
    assert visiteur.json() == connecte.json()
    assert sorted(item["titre"] for item in visiteur.json()) == [
        "Vélo de ville",
        "Vélo électrique",
    ]
    assert visiteur.headers["X-Total-Count"] == "2"
    assert connecte.headers["X-Total-Count"] == "2"


@pytest.mark.parametrize("q", ["", "   "])
def test_recherche_ac_01_7_texte_vide_ou_espaces_liste_tout(
    db: Session, alice: User, raw_client: TestClient, q: str
) -> None:
    _ajouter(db, alice, "Vélo de ville")
    _ajouter(db, alice, "Perceuse")

    response = raw_client.get("/items", params={"q": q})

    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.headers["X-Total-Count"] == "2"


def test_recherche_ac_01_8_moins_de_3_caracteres_refuse(
    raw_client: TestClient,
) -> None:
    erreur = _erreur(raw_client.get("/items", params={"q": "ve"}))

    assert erreur["loc"][-1] == "q"
    assert "3 caractères" in erreur["msg"]


def test_recherche_ac_01_8_longueur_comptee_apres_retrait_des_espaces(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter(db, alice, "Vélo de ville")

    refuse = raw_client.get("/items", params={"q": "  ve  "})
    accepte = raw_client.get("/items", params={"q": " vel "})

    assert _erreur(refuse)["loc"][-1] == "q"
    assert accepte.status_code == 200
    assert [item["titre"] for item in accepte.json()] == ["Vélo de ville"]


def test_recherche_ac_01_9_plus_de_100_caracteres_refuse(
    raw_client: TestClient,
) -> None:
    refuse = raw_client.get("/items", params={"q": "a" * 101})
    accepte = raw_client.get("/items", params={"q": "a" * 100})

    erreur = _erreur(refuse)
    assert erreur["loc"][-1] == "q"
    assert "100 caractères" in erreur["msg"]
    assert accepte.status_code == 200
    assert accepte.json() == []


@pytest.mark.parametrize("tarif_max", ["0", "-1", "abc"])
def test_recherche_ac_02_4_tarif_maximum_invalide_refuse(
    raw_client: TestClient, tarif_max: str
) -> None:
    erreur = _erreur(raw_client.get("/items", params={"tarif_max": tarif_max}))

    assert erreur["loc"][-1] == "tarif_max"
    assert "strictement positif" in erreur["msg"]


def test_recherche_ac_03_1_total_dans_l_en_tete(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter_45(db, alice)

    response = raw_client.get("/items")

    assert response.status_code == 200
    assert len(response.json()) == 20
    assert response.headers["X-Total-Count"] == "45"


def test_recherche_ac_03_5_skip_au_dela_renvoie_liste_vide_et_total(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter_45(db, alice)

    response = raw_client.get("/items", params={"skip": 180})

    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["X-Total-Count"] == "45"


def test_recherche_caractere_nul_dans_q_refuse_en_422(raw_client: TestClient) -> None:
    erreur = _erreur(raw_client.get("/items", params={"q": "abc\x00def"}))

    assert erreur["loc"][-1] == "q"
    assert "caractère nul" in erreur["msg"]


def test_recherche_tarif_maximum_au_dela_de_la_colonne_accepte(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter(db, alice, "Vélo de ville")

    response = raw_client.get("/items", params={"tarif_max": "1000000"})

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == ["Vélo de ville"]


def test_recherche_tarif_maximum_a_trois_decimales_reste_inclusif_au_centime_pres(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter(db, alice, "Vélo de ville")

    response = raw_client.get("/items", params={"tarif_max": "4.995"})

    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["X-Total-Count"] == "0"


def test_recherche_tarif_maximum_demesure_ne_provoque_pas_de_500(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter(db, alice, "Vélo de ville")

    response = raw_client.get("/items", params={"tarif_max": "1e200000"})

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == ["Vélo de ville"]


def test_recherche_tarif_maximum_minuscule_ne_provoque_pas_de_500(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    _ajouter(db, alice, "Vélo de ville")

    response = raw_client.get("/items", params={"tarif_max": "1e-200000"})

    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["X-Total-Count"] == "0"


def test_recherche_tarif_maximum_arrondi_au_centime_inferieur_garde_l_objet_au_centime(
    db: Session, alice: User, raw_client: TestClient
) -> None:
    db.add(Item(owner_id=alice.id, titre="Vélo de ville", tarif_jour=Decimal("4.99")))
    db.flush()

    response = raw_client.get("/items", params={"tarif_max": "4.999"})

    assert response.status_code == 200
    assert [item["titre"] for item in response.json()] == ["Vélo de ville"]
