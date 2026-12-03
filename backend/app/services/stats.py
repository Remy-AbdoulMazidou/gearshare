from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.repositories.stats import StatistiquesObjetBrutes, StatsRepository

CENTIME = Decimal("0.01")
CENT = Decimal("100")


@dataclass(frozen=True)
class StatistiquesObjet:
    item_id: int
    titre: str
    demandes: int
    en_attente: int
    acceptees: int
    refusees: int
    annulees: int
    jours: int
    revenu: Decimal
    taux_acceptation: int | None


@dataclass(frozen=True)
class StatistiquesTotales:
    demandes: int
    en_attente: int
    acceptees: int
    refusees: int
    annulees: int
    jours: int
    revenu: Decimal
    taux_acceptation: int | None


@dataclass(frozen=True)
class TableauStats:
    objets: list[StatistiquesObjet]
    total: StatistiquesTotales


class StatsService:
    def __init__(self, repository: StatsRepository) -> None:
        self.repository = repository

    def get_for_owner(self, owner_id: int) -> TableauStats:
        agregats = self.repository.list_for_owner(owner_id)
        objets = [self._to_stats_objet(row) for row in agregats]
        total = self._total(objets)
        return TableauStats(objets=objets, total=total)

    @staticmethod
    def _to_stats_objet(row: StatistiquesObjetBrutes) -> StatistiquesObjet:
        acceptees = row.active + row.terminee
        revenu = (row.tarif_jour * row.jours).quantize(CENTIME)
        return StatistiquesObjet(
            item_id=row.item_id,
            titre=row.titre,
            demandes=row.demandes,
            en_attente=row.en_attente,
            acceptees=acceptees,
            refusees=row.refusee,
            annulees=row.annulee,
            jours=row.jours,
            revenu=revenu,
            taux_acceptation=StatsService._taux(acceptees, row.refusee),
        )

    @staticmethod
    def _total(objets: list[StatistiquesObjet]) -> StatistiquesTotales:
        demandes = sum(objet.demandes for objet in objets)
        en_attente = sum(objet.en_attente for objet in objets)
        acceptees = sum(objet.acceptees for objet in objets)
        refusees = sum(objet.refusees for objet in objets)
        annulees = sum(objet.annulees for objet in objets)
        jours = sum(objet.jours for objet in objets)
        revenu = sum((objet.revenu for objet in objets), Decimal("0.00")).quantize(
            CENTIME
        )
        return StatistiquesTotales(
            demandes=demandes,
            en_attente=en_attente,
            acceptees=acceptees,
            refusees=refusees,
            annulees=annulees,
            jours=jours,
            revenu=revenu,
            taux_acceptation=StatsService._taux(acceptees, refusees),
        )

    @staticmethod
    def _taux(acceptees: int, refusees: int) -> int | None:
        decisions = acceptees + refusees
        if decisions == 0:
            return None
        return int(
            (Decimal(acceptees) * CENT / Decimal(decisions)).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )
        )
