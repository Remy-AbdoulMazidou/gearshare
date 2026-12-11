from sqlalchemy import event, text
from sqlalchemy.orm import Session

from app.models import Item, User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.services.item import ItemService


def _service(db: Session) -> ItemService:
    return ItemService(ItemRepository(db), AvisRepository(db))


def _ajouter(
    db: Session, alice: User, titre: str, description: str | None = None
) -> Item:
    item = Item(owner_id=alice.id, titre=titre, description=description, tarif_jour=5)
    db.add(item)
    db.flush()
    return item


def _titres(db: Session, q: str) -> list[str]:
    return sorted(item.titre for item in _service(db).list(q=q))


def test_recherche_normalisation_retire_accents_et_casse(db: Session) -> None:
    resultat = db.scalar(text("SELECT gearshare_normaliser('Vélo De Ville')"))

    assert resultat == "velo de ville"


def test_recherche_index_trigramme_existe_dans_la_base_de_test(db: Session) -> None:
    # create_all n'a pu créer l'index que si la fonction existait déjà.
    definition = db.scalar(text(
        "SELECT indexdef FROM pg_indexes "
        "WHERE tablename = 'items' AND indexname = 'items_recherche_trgm_idx'"
    ))

    assert definition is not None
    assert "USING gin" in definition
    assert "gin_trgm_ops" in definition


def test_recherche_ac_01_1_velo_trouve_velo_de_ville(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Vélo de ville")
    _ajouter(db, alice, "Tente 2 places")

    assert _titres(db, "velo") == ["Vélo de ville"]


def test_recherche_ac_01_2_majuscules_ignorees(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Perceuse")
    _ajouter(db, alice, "Tente 2 places")

    assert _titres(db, "PERCEUSE") == ["Perceuse"]


def test_recherche_ac_01_3_mot_dans_la_description(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Outil", "visseuse-perceuse 18V")
    _ajouter(db, alice, "Tente 2 places", "Pour deux personnes")

    assert _titres(db, "perceuse") == ["Outil"]


def test_recherche_ac_01_4_aucun_objet_ne_correspond(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Vélo de ville", "Trois vitesses")
    _ajouter(db, alice, "Tente 2 places")

    assert _titres(db, "theodolite") == []


def test_recherche_ac_01_5_pourcent_cherche_tel_quel(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Lot 100% neuf")
    _ajouter(db, alice, "Lot 1000 neuf")

    assert _titres(db, "100%") == ["Lot 100% neuf"]


def test_recherche_ac_01_5_souligne_cherche_tel_quel(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Câble a_b")
    _ajouter(db, alice, "Câble axb")

    assert _titres(db, "a_b") == ["Câble a_b"]


def test_recherche_antislash_cherche_tel_quel(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Lot a\\b")
    _ajouter(db, alice, "Lot ab")

    assert _titres(db, "a\\b") == ["Lot a\\b"]


def test_recherche_phrase_entiere_cherchee_comme_une_sous_chaine(
    db: Session, alice: User
) -> None:
    _ajouter(db, alice, "Perceuse Bosch 18V")
    _ajouter(db, alice, "Bosch perceuse")

    assert _titres(db, "perceuse bosch") == ["Perceuse Bosch 18V"]


def test_recherche_objet_sans_description_trouve_par_son_titre(
    db: Session, alice: User
) -> None:
    _ajouter(db, alice, "Vélo de ville", None)

    assert _titres(db, "velo") == ["Vélo de ville"]


def test_recherche_requete_utilise_l_index_trigramme(db: Session, alice: User) -> None:
    # Given : la requête réellement émise par le repository pour une recherche.
    _ajouter(db, alice, "Vélo de ville")
    requetes: list[tuple[str, object]] = []

    def capturer(conn, cursor, statement, parameters, context, executemany):
        requetes.append((statement, parameters))

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", capturer)
    try:
        _service(db).list(q="velo")
    finally:
        event.remove(connection, "before_cursor_execute", capturer)
    statement, parameters = requetes[0]

    # When : on demande son plan. Sur une petite table, le planificateur
    # préférerait le Seq Scan même avec un index utilisable.
    connection.exec_driver_sql("SET LOCAL enable_seqscan = off")
    plan = "\n".join(
        ligne for (ligne,) in connection.exec_driver_sql(f"EXPLAIN {statement}", parameters)
    )

    # Then : le plan passe par l'index trigramme. Ce test prouve que la requête et
    # l'index de la base de test utilisent la même expression, pas que la base de
    # test et la migration sont identiques.
    assert "items_recherche_trgm_idx" in plan
