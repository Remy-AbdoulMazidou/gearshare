from sqlalchemy import text
from sqlalchemy.orm import Session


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
