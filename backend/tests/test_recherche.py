from decimal import Decimal

from sqlalchemy import event, text
from sqlalchemy.orm import Session

from app.models import Item, User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.services.item import ItemService


def _service(db: Session) -> ItemService:
    return ItemService(ItemRepository(db), AvisRepository(db))


def _ajouter(
    db: Session,
    alice: User,
    titre: str,
    description: str | None = None,
    *,
    tarif_jour: str = "5",
    disponible: bool = True,
) -> Item:
    item = Item(
        owner_id=alice.id,
        titre=titre,
        description=description,
        tarif_jour=Decimal(tarif_jour),
        disponible=disponible,
    )
    db.add(item)
    db.flush()
    return item


def _titres(db: Session, q: str) -> list[str]:
    return sorted(item.titre for item in _service(db).list(q=q).items)


def _requetes_emises(db: Session, **criteres) -> list[tuple[str, object]]:
    """Requêtes SQL réellement émises par ItemService.list, avec leurs paramètres."""
    requetes: list[tuple[str, object]] = []

    def capturer(conn, cursor, statement, parameters, context, executemany):
        requetes.append((statement, parameters))

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", capturer)
    try:
        _service(db).list(**criteres)
    finally:
        event.remove(connection, "before_cursor_execute", capturer)
    return requetes


def _plan(db: Session, statement: str, parameters: object) -> str:
    # Sur une petite table, le planificateur préférerait le Seq Scan même avec
    # un index utilisable.
    connection = db.connection()
    connection.exec_driver_sql("SET LOCAL enable_seqscan = off")
    return "\n".join(
        ligne for (ligne,) in connection.exec_driver_sql(f"EXPLAIN {statement}", parameters)
    )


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
    # Given : la requête de la page réellement émise par le repository.
    _ajouter(db, alice, "Vélo de ville")
    statement, parameters = next(
        (statement, parameters)
        for statement, parameters in _requetes_emises(db, q="velo")
        if "LIMIT" in statement
    )

    # When : on demande son plan.
    plan = _plan(db, statement, parameters)

    # Then : le plan passe par l'index trigramme. Ce test prouve que la requête et
    # l'index de la base de test utilisent la même expression, pas que la base de
    # test et la migration sont identiques.
    assert "items_recherche_trgm_idx" in plan


def test_recherche_comptage_utilise_l_index_trigramme(db: Session, alice: User) -> None:
    # Given : la requête de total réellement émise par le repository.
    _ajouter(db, alice, "Vélo de ville")
    statement, parameters = next(
        (statement, parameters)
        for statement, parameters in _requetes_emises(db, q="velo")
        if "count(*)" in statement
    )

    # When / Then : elle passe aussi par l'index trigramme.
    assert "items_recherche_trgm_idx" in _plan(db, statement, parameters)


def test_recherche_ac_02_1_seulement_les_disponibles(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Vélo de ville", disponible=True)
    _ajouter(db, alice, "Tente 2 places", disponible=False)

    page = _service(db).list(disponible=True)

    assert [item.titre for item in page.items] == ["Vélo de ville"]
    assert page.total == 1


def test_recherche_ac_02_2_tarif_maximum_inclusif(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Objet à 3 €", tarif_jour="3")
    _ajouter(db, alice, "Objet à 5 €", tarif_jour="5")
    _ajouter(db, alice, "Objet à 8 €", tarif_jour="8")

    page = _service(db).list(tarif_max=Decimal("5"))

    assert sorted(item.titre for item in page.items) == ["Objet à 3 €", "Objet à 5 €"]
    assert page.total == 2


def test_recherche_ac_02_3_texte_et_filtres_combines(db: Session, alice: User) -> None:
    _ajouter(db, alice, "Vélo de ville", tarif_jour="5", disponible=True)
    _ajouter(db, alice, "Vélo de course", tarif_jour="5", disponible=False)
    _ajouter(db, alice, "Vélo électrique", tarif_jour="15", disponible=True)
    _ajouter(db, alice, "Tente 2 places", tarif_jour="5", disponible=True)

    page = _service(db).list(q="velo", disponible=True, tarif_max=Decimal("10"))

    assert [item.titre for item in page.items] == ["Vélo de ville"]
    assert page.total == 1


def _ajouter_objets(db: Session, alice: User, nombre: int) -> list[int]:
    objets = [Item(owner_id=alice.id, titre=f"Objet {i}", tarif_jour=5) for i in range(nombre)]
    db.add_all(objets)
    db.flush()
    return [objet.id for objet in objets]


def test_recherche_ac_03_1_total_independant_de_la_page(db: Session, alice: User) -> None:
    _ajouter_objets(db, alice, 45)

    page = _service(db).list(skip=0, limit=20)

    assert len(page.items) == 20
    assert page.total == 45


def test_recherche_ac_03_2_plus_recents_d_abord(db: Session, alice: User) -> None:
    ids = _ajouter_objets(db, alice, 5)

    page = _service(db).list()

    assert [item.id for item in page.items] == sorted(ids, reverse=True)


def test_recherche_ac_03_3_trois_pages_sans_doublon_ni_oubli(
    db: Session, alice: User
) -> None:
    ids = _ajouter_objets(db, alice, 45)

    vus = [
        item.id
        for skip in (0, 20, 40)
        for item in _service(db).list(skip=skip, limit=20).items
    ]

    assert len(vus) == 45
    assert sorted(vus) == sorted(ids)


def test_recherche_ac_03_5_page_au_dela_de_la_derniere(db: Session, alice: User) -> None:
    _ajouter_objets(db, alice, 45)

    page = _service(db).list(skip=180, limit=20)

    assert page.items == []
    assert page.total == 45
