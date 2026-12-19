from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.api.deps import CurrentUser, DbSession
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.schemas.error import ERREUR_401, ERREUR_403, ERREUR_404, ERREUR_409
from app.schemas.item import ItemCreate, ItemDetail, ItemRead, ItemsQuery, ItemUpdate
from app.services.item import ItemService

router = APIRouter(prefix="/items", tags=["items"])


def get_item_service(db: DbSession) -> ItemService:
    return ItemService(ItemRepository(db), AvisRepository(db))


ItemServiceDependency = Annotated[ItemService, Depends(get_item_service)]


EN_TETE_TOTAL = "X-Total-Count"


@router.get(
    "",
    response_model=list[ItemRead],
    responses={
        200: {
            "headers": {
                EN_TETE_TOTAL: {
                    "description": (
                        "Nombre total d'objets correspondant aux critères, "
                        "indépendamment de skip et limit."
                    ),
                    "schema": {"type": "integer"},
                }
            }
        }
    },
)
def list_items(
    service: ItemServiceDependency,
    response: Response,
    params: Annotated[ItemsQuery, Query()],
):
    page = service.list(**params.model_dump())
    response.headers[EN_TETE_TOTAL] = str(page.total)
    return page.items


@router.post(
    "",
    response_model=ItemRead,
    status_code=201,
    responses={**ERREUR_401},
)
def create_item(
    payload: ItemCreate, service: ItemServiceDependency, current_user: CurrentUser
):
    return service.create(payload, current_user)


@router.get(
    "/{item_id}",
    response_model=ItemDetail,
    responses={**ERREUR_404},
)
def get_item(
    service: ItemServiceDependency, item_id: int = Path(ge=1)
):
    return service.get_detail(item_id)


@router.put(
    "/{item_id}",
    response_model=ItemRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404},
)
def replace_item(
    payload: ItemCreate,
    service: ItemServiceDependency,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return service.replace(item_id, payload, current_user)


@router.patch(
    "/{item_id}",
    response_model=ItemRead,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404},
)
def update_item(
    payload: ItemUpdate,
    service: ItemServiceDependency,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    return service.update(item_id, payload, current_user)


@router.delete(
    "/{item_id}",
    status_code=204,
    response_class=Response,
    responses={**ERREUR_401, **ERREUR_403, **ERREUR_404, **ERREUR_409},
)
def delete_item(
    service: ItemServiceDependency,
    current_user: CurrentUser,
    item_id: int = Path(ge=1),
):
    service.delete(item_id, current_user)
