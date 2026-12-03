import logging

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.models.user import User
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import ReservationCreate

logger = logging.getLogger(__name__)


def envoyer_notification_annulation(reservation_id: int) -> None:
    logger.info("Notification d'annulation envoyée pour la réservation %s", reservation_id)


class ReservationService:
    def __init__(
        self,
        repository: ReservationRepository,
        item_repository: ItemRepository,
    ) -> None:
        self.repository = repository
        self.item_repository = item_repository

    def list(
        self,
        *,
        item_id: int | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Reservation]:
        return self.repository.list(item_id=item_id, skip=skip, limit=limit)

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.repository.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(
                f"Réservation {reservation_id} introuvable"
            )
        return reservation

    def create(
        self, payload: ReservationCreate, current_user: User
    ) -> Reservation:
        item = self.item_repository.get(payload.item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {payload.item_id} introuvable")
        if item.owner_id == current_user.id:
            raise AccesRefuse("Un propriétaire ne peut pas demander son propre item")
        if not item.disponible:
            raise ConflitMetier(f"Item {payload.item_id} indisponible")
        if self.repository.has_active_overlap(
            payload.item_id, payload.date_debut, payload.date_fin
        ):
            raise ConflitMetier("Le créneau demandé est déjà réservé")
        if self.repository.has_pending_overlap(
            payload.item_id,
            current_user.id,
            payload.date_debut,
            payload.date_fin,
        ):
            raise ConflitMetier(
                "Une demande en attente chevauche déjà ce créneau"
            )
        return self.repository.add(
            Reservation(
                item_id=payload.item_id,
                borrower_id=current_user.id,
                date_debut=payload.date_debut,
                date_fin=payload.date_fin,
                statut="en_attente",
            )
        )

    def accept(
        self, reservation_id: int, current_user: User
    ) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.item.owner_id != current_user.id:
            raise AccesRefuse(
                f"Accès refusé pour la réservation {reservation_id}"
            )
        if reservation.statut != "en_attente":
            raise ConflitMetier(
                f"Réservation {reservation_id} non en attente"
            )
        if self.repository.has_active_overlap(
            reservation.item_id,
            reservation.date_debut,
            reservation.date_fin,
        ):
            raise ConflitMetier("Le créneau demandé est déjà réservé")
        return self.repository.activate(reservation)

    def reject(
        self, reservation_id: int, current_user: User
    ) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.item.owner_id != current_user.id:
            raise AccesRefuse(
                f"Accès refusé pour la réservation {reservation_id}"
            )
        if reservation.statut != "en_attente":
            raise ConflitMetier(
                f"Réservation {reservation_id} non en attente"
            )
        return self.repository.update_status(reservation, "refusee")

    def withdraw(
        self, reservation_id: int, current_user: User
    ) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.borrower_id != current_user.id:
            raise AccesRefuse(
                f"Accès refusé pour la réservation {reservation_id}"
            )
        if reservation.statut != "en_attente":
            raise ConflitMetier(
                f"Réservation {reservation_id} non en attente"
            )
        return self.repository.update_status(reservation, "annulee")

    def cancel(self, reservation_id: int, current_user: User) -> Reservation:
        reservation = self.get(reservation_id)
        item = self.item_repository.get(reservation.item_id)
        if (
            reservation.borrower_id != current_user.id
            and (item is None or item.owner_id != current_user.id)
        ):
            raise AccesRefuse(f"Accès refusé pour la réservation {reservation_id}")
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} non active"
            )
        reservation.statut = "annulee"
        try:
            envoyer_notification_annulation(reservation_id=reservation_id)
        except (ConnectionError, TimeoutError):
            logger.warning(
                "Notification d'annulation non envoyée pour la réservation %s",
                reservation_id,
            )
        return reservation

    def complete(
        self, reservation_id: int, current_user: User
    ) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.item.owner_id != current_user.id:
            raise AccesRefuse(
                f"Accès refusé pour la réservation {reservation_id}"
            )
        if reservation.statut != "active":
            raise ConflitMetier(
                f"Réservation {reservation_id} non active"
            )
        return self.repository.update_status(reservation, "terminee")
