from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentUser, DbSession
from app.repositories.stats import StatsRepository
from app.schemas.error import ERREUR_401
from app.schemas.stats import StatsRead
from app.services.stats import StatsService

router = APIRouter(tags=["stats"])


def get_stats_service(db: DbSession) -> StatsService:
    return StatsService(StatsRepository(db))


StatsServiceDependency = Annotated[StatsService, Depends(get_stats_service)]


@router.get(
    "/stats",
    response_model=StatsRead,
    responses={**ERREUR_401},
)
def get_stats(
    service: StatsServiceDependency,
    current_user: CurrentUser,
):
    return service.get_for_owner(current_user.id)
