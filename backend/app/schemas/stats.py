from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class StatistiquesObjetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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


class StatistiquesTotalesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    demandes: int
    en_attente: int
    acceptees: int
    refusees: int
    annulees: int
    jours: int
    revenu: Decimal
    taux_acceptation: int | None


class StatsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    objets: list[StatistiquesObjetRead]
    total: StatistiquesTotalesRead
