from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CurrentUser, DbSession, OptionalCurrentUser
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.error import ERREUR_401, ERREUR_403, ERREUR_404, ERREUR_409
from app.schemas.reservation import ReservationCreate, ReservationRead, ReservationUpdate
from app.services.reservation import ReservationService

router = APIRouter(prefix="/reservations", tags=["reservations"])


def get_reservation_service(db: DbSession) -> ReservationService:
    return ReservationService(
        ReservationRepository(db), ItemRepository(db)
    )


ReservationServiceDependency = Annotated[
    ReservationService, Depends(get_reservation_service)
]


@router.get(
    "",
    response_model=list[ReservationRead],
    responses={**ERREUR_401},
)
def list_reservations(
    service: ReservationServiceDependency,
    current_user: OptionalCurrentUser,
    item_id: int | None = Query(default=None, ge=1),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    return service.list(
        current_user=current_user, item_id=item_id, skip=skip, limit=limit
    )


@router.post(
    "",
    response_model=ReservationRead,
    status_code=201,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def create_reservation(
    payload: ReservationCreate,
    service: ReservationServiceDependency,
    current_user: CurrentUser,
):
    return service.create(payload, current_user)


@router.get(
    "/{reservation_id}",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_404},
)
def get_reservation(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.get_visible(reservation_id, current_user)


@router.patch(
    "/{reservation_id}",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def update_reservation(
    payload: ReservationUpdate,
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.cancel(reservation_id, current_user)


@router.post(
    "/{reservation_id}/accepter",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def accepter_reservation(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.accept(reservation_id, current_user)


@router.post(
    "/{reservation_id}/refuser",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def refuser_reservation(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.reject(reservation_id, current_user)


@router.post(
    "/{reservation_id}/retirer",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def retirer_demande(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.withdraw(reservation_id, current_user)


@router.post(
    "/{reservation_id}/annuler",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def annuler_reservation(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.cancel(reservation_id, current_user)


@router.post(
    "/{reservation_id}/cloturer",
    response_model=ReservationRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def cloturer_reservation(
    service: ReservationServiceDependency,
    current_user: CurrentUser,
    reservation_id: int = Path(ge=1),
):
    return service.complete(reservation_id, current_user)
