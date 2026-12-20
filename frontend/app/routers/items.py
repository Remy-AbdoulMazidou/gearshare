from math import ceil
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "items/form.html",
        {"messages": [], "saisie": {}},
    )


TAILLE_PAGE = 20
# Même valeur que SKIP_MAX dans backend/app/schemas/item.py (OFFSET bigint de
# PostgreSQL). Au-delà, l'API refuserait skip.
SKIP_MAX = 2**63 - 1
# int() refuse une chaîne de plus de 4 300 chiffres (ValueError, donc 500). Bien
# en deçà, une page de 100 chiffres dépasse déjà SKIP_MAX de très loin.
PAGE_CHIFFRES_MAX = 100
MESSAGE_PAGE_INVALIDE = "Le numéro de page doit être un entier supérieur ou égal à 1."
MESSAGE_PAGE_TROP_GRANDE = "Le numéro de page est trop grand."


def _lire_page(page: str | None) -> int:
    """Numéro de page demandé, 1 s'il est absent.

    Lève ValueError, avec le message à afficher, s'il est invalide.
    """
    if page is None or page == "":
        return 1
    # Chiffres ASCII seulement : int() accepterait aussi 2_0, +2 ou des chiffres
    # pleine chasse.
    if not (page.isascii() and page.isdigit()):
        raise ValueError(MESSAGE_PAGE_INVALIDE)
    if len(page) > PAGE_CHIFFRES_MAX:
        raise ValueError(MESSAGE_PAGE_TROP_GRANDE)
    numero = int(page)
    if numero < 1:
        raise ValueError(MESSAGE_PAGE_INVALIDE)
    return numero


def _url_page(saisie: dict[str, Any], numero: int) -> str:
    """URL de la page Objets avec les mêmes critères et un autre numéro de page."""
    params: dict[str, Any] = {}
    if saisie["q"]:
        params["q"] = saisie["q"]
    if saisie["disponible"]:
        params["disponible"] = "true"
    if saisie["tarif_max"]:
        params["tarif_max"] = saisie["tarif_max"]
    params["page"] = numero
    return f"/items?{urlencode(params)}"


@router.get("/items", response_class=HTMLResponse)
def list_items_page(
    request: Request,
    q: str | None = None,
    disponible: str | None = None,
    tarif_max: str | None = None,
    page: str | None = None,
) -> HTMLResponse:
    # Paramètres en chaînes : sinon FastAPI refuserait lui-même tarif_max=abc ou
    # page=abc, avec son propre message et avant celui prévu par la fiche.
    saisie = {
        "q": q or "",
        "disponible": disponible == "true",
        "tarif_max": tarif_max or "",
    }
    contexte: dict[str, Any] = {"saisie": saisie, "messages": [], "items": []}

    try:
        numero = _lire_page(page)
    except ValueError as exc:
        contexte["messages"] = [str(exc)]
        return templates.TemplateResponse(
            request, "items/list.html", contexte, status_code=422
        )

    try:
        items, total = api_client.list_items(
            q=saisie["q"],
            disponible=saisie["disponible"],
            # Virgule décimale française : l'API attend un point. La saisie, elle,
            # est réaffichée et gardée dans les liens telle qu'elle a été tapée.
            tarif_max=saisie["tarif_max"].replace(",", "."),
            # Une page aussi lointaine est de toute façon au-delà de la dernière :
            # elle s'affiche comme telle, sans message.
            skip=min((numero - 1) * TAILLE_PAGE, SKIP_MAX),
            limit=TAILLE_PAGE,
        )
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        contexte["messages"] = exc.messages()
        return templates.TemplateResponse(
            request, "items/list.html", contexte, status_code=422
        )

    # Avec un total nul, une page quand même : jamais « page 1 sur 0 ».
    nombre_pages = max(1, ceil(total / TAILLE_PAGE))
    contexte.update(
        items=items,
        total=total,
        page=numero,
        nombre_pages=nombre_pages,
        critere_saisi=bool(saisie["q"].strip() or saisie["disponible"] or saisie["tarif_max"]),
        url_precedente=(
            _url_page(saisie, numero - 1) if 1 < numero <= nombre_pages else None
        ),
        url_suivante=_url_page(saisie, numero + 1) if numero < nombre_pages else None,
        url_premiere=_url_page(saisie, 1) if numero > nombre_pages else None,
    )
    return templates.TemplateResponse(request, "items/list.html", contexte)


@router.post("/items")
def create_item(
    request: Request,
    token: Token,
    titre: str = Form(),
    description: str = Form(""),
    tarif_jour: float = Form(),
    disponible: bool = Form(False),
) -> Response:
    saisie = {
        "titre": titre,
        "description": description,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    payload = {
        "titre": titre,
        "description": description or None,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    try:
        item = api_client.create_item(payload, token=token)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"messages": exc.messages(), "saisie": saisie},
            status_code=422,
        )
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    item = api_client.get_item(item_id)
    reservations = api_client.list_reservations(token, item_id)
    current_user = api_client.get_current_user(token) if token else None
    return templates.TemplateResponse(
        request,
        "items/detail.html",
        {
            "item": item,
            "reservations": reservations,
            "current_user": current_user,
            "messages": [],
            "saisie": {},
        },
    )
