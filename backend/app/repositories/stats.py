from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Integer, case, func, select, type_coerce
from sqlalchemy.orm import Session

from app.models.item import Item
from app.models.reservation import Reservation


@dataclass(frozen=True)
class StatistiquesObjetBrutes:
    item_id: int
    titre: str
    tarif_jour: Decimal
    demandes: int
    en_attente: int
    active: int
    terminee: int
    refusee: int
    annulee: int
    jours: int


class StatsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_owner(self, owner_id: int) -> list[StatistiquesObjetBrutes]:
        duree = type_coerce(
            Reservation.date_fin - Reservation.date_debut,
            Integer,
        )
        demande_activee = Reservation.statut.in_(("active", "terminee"))
        stmt = (
            select(
                Item.id,
                Item.titre,
                Item.tarif_jour,
                func.coalesce(func.count(Reservation.id), 0).label("demandes"),
                self._count_status("en_attente").label("en_attente"),
                self._count_status("active").label("active"),
                self._count_status("terminee").label("terminee"),
                self._count_status("refusee").label("refusee"),
                self._count_status("annulee").label("annulee"),
                func.coalesce(
                    func.sum(case((demande_activee, duree), else_=0)),
                    0,
                ).label("jours"),
            )
            .select_from(Item)
            .outerjoin(Reservation, Reservation.item_id == Item.id)
            .where(Item.owner_id == owner_id)
            .group_by(Item.id, Item.titre, Item.tarif_jour)
            .order_by(
                func.count(Reservation.id).desc(),
                Item.titre,
                Item.id,
            )
        )
        rows = self.db.execute(stmt).tuples().all()
        return [StatistiquesObjetBrutes(*row) for row in rows]

    @staticmethod
    def _count_status(statut: str):
        return func.coalesce(
            func.sum(case((Reservation.statut == statut, 1), else_=0)),
            0,
        )
