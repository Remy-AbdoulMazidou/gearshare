from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflitMetier
from app.models.item import TEXTE_RECHERCHE, Item
from app.models.reservation import Reservation

RESERVATION_ITEM_FOREIGN_KEY = "reservations_item_id_fkey"


def _echapper_like(texte: str) -> str:
    """Fait chercher \\, % et _ tels quels dans un LIKE ... ESCAPE '\\'."""
    return texte.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def list(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
    ) -> list[Item]:
        stmt = select(Item).options(selectinload(Item.owner))
        if q is not None:
            motif = f"%{_echapper_like(q)}%"
            stmt = stmt.where(
                TEXTE_RECHERCHE.like(func.gearshare_normaliser(motif), escape="\\")
            )
        if disponible is not None:
            stmt = stmt.where(Item.disponible.is_(disponible))
        stmt = stmt.order_by(Item.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt).all())

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()
        self.db.refresh(item)
        return item

    def has_reservations(self, item_id: int) -> bool:
        stmt = select(exists().where(Reservation.item_id == item_id))
        return bool(self.db.scalar(stmt))

    def delete(self, item: Item) -> None:
        try:
            with self.db.begin_nested():
                self.db.delete(item)
                self.db.flush()
        except IntegrityError as exc:
            if exc.orig.diag.constraint_name == RESERVATION_ITEM_FOREIGN_KEY:
                raise ConflitMetier(
                    f"L'objet {item.id} a des réservations : "
                    "rendez-le indisponible plutôt que de le supprimer."
                ) from exc
            raise
