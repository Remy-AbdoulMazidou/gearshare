from datetime import date

from sqlalchemy import Select, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflitMetier
from app.models.item import Item
from app.models.reservation import Reservation
from app.models.user import User

ACTIVE_EXCLUDE_CONSTRAINT_NAME = "reservations_active_no_overlap"
PENDING_EXCLUDE_CONSTRAINT_NAME = "reservations_pending_no_overlap"


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def update_status(
        self, reservation: Reservation, statut: str
    ) -> Reservation:
        reservation.statut = statut
        self.db.flush()
        return reservation

    def activate(self, reservation: Reservation) -> Reservation:
        try:
            with self.db.begin_nested():
                reservation.statut = "active"
                self.db.flush()
        except IntegrityError as exc:
            constraint_name = exc.orig.diag.constraint_name
            if constraint_name == ACTIVE_EXCLUDE_CONSTRAINT_NAME:
                raise ConflitMetier(
                    "Le créneau demandé est déjà réservé"
                ) from exc
            raise
        return reservation

    def list_visible(
        self,
        *,
        user_id: int | None,
        item_id: int | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[tuple[Reservation, int, str]]:
        stmt = self._visible_reservations(user_id)
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        stmt = stmt.order_by(Reservation.id).offset(skip).limit(limit)
        return list(self.db.execute(stmt).tuples().all())

    def get_visible(
        self, reservation_id: int, user_id: int
    ) -> tuple[Reservation, int, str] | None:
        stmt = self._visible_reservations(user_id).where(
            Reservation.id == reservation_id
        )
        row = self.db.execute(stmt).tuples().first()
        return tuple(row) if row is not None else None

    def _visible_reservations(
        self, user_id: int | None
    ) -> Select[tuple[Reservation, int, str]]:
        stmt = (
            select(Reservation, Item.owner_id, User.display_name)
            .join(Item, Item.id == Reservation.item_id)
            .join(User, User.id == Reservation.borrower_id)
        )
        if user_id is None:
            return stmt.where(Reservation.statut == "active")
        return stmt.where(
            or_(
                Reservation.statut == "active",
                Reservation.borrower_id == user_id,
                Item.owner_id == user_id,
            )
        )

    def add(self, reservation: Reservation) -> Reservation:
        try:
            with self.db.begin_nested():
                self.db.add(reservation)
                self.db.flush()
        except IntegrityError as exc:
            constraint_name = exc.orig.diag.constraint_name
            if constraint_name == ACTIVE_EXCLUDE_CONSTRAINT_NAME:
                raise ConflitMetier(
                    "Le créneau demandé est déjà réservé"
                ) from exc
            if constraint_name == PENDING_EXCLUDE_CONSTRAINT_NAME:
                raise ConflitMetier(
                    "Une demande en attente chevauche déjà ce créneau"
                ) from exc
            raise
        self.db.refresh(reservation)
        return reservation

    def has_active_overlap(
        self,
        item_id: int,
        date_debut: date,
        date_fin: date,
    ) -> bool:
        stmt = select(Reservation.id).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < date_fin,
            Reservation.date_fin > date_debut,
        )
        return self.db.scalar(stmt) is not None

    def has_pending_overlap(
        self,
        item_id: int,
        borrower_id: int,
        date_debut: date,
        date_fin: date,
    ) -> bool:
        stmt = select(Reservation.id).where(
            Reservation.item_id == item_id,
            Reservation.borrower_id == borrower_id,
            Reservation.statut == "en_attente",
            Reservation.date_debut < date_fin,
            Reservation.date_fin > date_debut,
        )
        return self.db.scalar(stmt) is not None
