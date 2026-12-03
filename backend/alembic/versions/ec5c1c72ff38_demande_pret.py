"""demande pret

Revision ID: ec5c1c72ff38
Revises: cf49f5158107
Create Date: 2026-12-03 16:21:51.062420

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'ec5c1c72ff38'
down_revision: str | None = 'cf49f5158107'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("statut_valide", "reservations", type_="check")
    op.create_check_constraint(
        "statut_valide",
        "reservations",
        "statut IN ('en_attente', 'active', 'terminee', 'annulee', 'refusee')",
    )
    op.execute(
        """
        ALTER TABLE reservations
        ADD CONSTRAINT reservations_pending_no_overlap
        EXCLUDE USING gist (
            item_id WITH =,
            borrower_id WITH =,
            daterange(date_debut, date_fin, '[)') WITH &&
        ) WHERE (statut = 'en_attente')
        """
    )


def downgrade() -> None:
    op.drop_constraint("reservations_pending_no_overlap", "reservations")
    op.execute(
        """
        UPDATE reservations
        SET statut = 'annulee'
        WHERE statut IN ('en_attente', 'refusee')
        """
    )
    op.drop_constraint("statut_valide", "reservations", type_="check")
    op.create_check_constraint(
        "statut_valide",
        "reservations",
        "statut IN ('active', 'annulee', 'terminee')",
    )
