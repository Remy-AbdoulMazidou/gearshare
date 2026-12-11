"""recherche trigramme

Revision ID: 363a6499aed3
Revises: 3d33d5a80723
Create Date: 2026-12-11 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '363a6499aed3'
down_revision: Union[str, None] = '3d33d5a80723'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    # unaccent() n'est pas IMMUTABLE : le dictionnaire donné explicitement rend
    # l'enveloppe utilisable dans un index d'expression.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION gearshare_normaliser(texte text)
        RETURNS text
        LANGUAGE sql
        IMMUTABLE
        PARALLEL SAFE
        STRICT
        AS $$
            SELECT lower(public.unaccent('public.unaccent'::regdictionary, texte))
        $$
        """
    )
    op.execute(
        """
        CREATE INDEX items_recherche_trgm_idx ON items
        USING gin (
            gearshare_normaliser(titre || ' ' || coalesce(description, ''))
            gin_trgm_ops
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS items_recherche_trgm_idx")
    op.execute("DROP FUNCTION IF EXISTS gearshare_normaliser(text)")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
    op.execute("DROP EXTENSION IF EXISTS unaccent")
