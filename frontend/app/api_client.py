import os
from datetime import date
from typing import Any

import httpx


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        if isinstance(self.detail, str):
            return [self.detail]
        if isinstance(self.detail, list):
            return [self._message(error) for error in self.detail]
        return [str(self.detail)]

    @staticmethod
    def _message(error: dict[str, Any]) -> str:
        msg = error["msg"].removeprefix("Value error, ")
        champ = error["loc"][-1]
        return msg if champ == "body" else f"{champ} : {msg}"


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    def _request(
        self, method: str, url: str, *, token: str | None = None, **kwargs: Any
    ) -> httpx.Response:
        """Envoie la requête et renvoie la réponse, ou lève ApiError."""
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response

    def _send(
        self, method: str, url: str, *, token: str | None = None, **kwargs: Any
    ) -> Any:
        response = self._request(method, url, token=token, **kwargs)
        return response.json() if response.content else None

    def list_items(
        self,
        *,
        q: str = "",
        disponible: bool = False,
        tarif_max: str = "",
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[dict[str, Any]], int]:
        """Renvoie les objets de la page et le total lu dans X-Total-Count."""
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if q:
            params["q"] = q
        if disponible:
            # Case décochée : rien n'est envoyé, surtout pas disponible=false.
            params["disponible"] = "true"
        if tarif_max:
            params["tarif_max"] = tarif_max
        response = self._request("GET", "/items", params=params)
        return response.json(), int(response.headers["X-Total-Count"])

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def get_current_user(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def get_stats(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/stats", token=token)

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/login",
            data={"username": email, "password": password},
        )

    def register(
        self, email: str, password: str, display_name: str
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={
                "email": email,
                "password": password,
                "display_name": display_name,
            },
        )

    def create_item(
        self, payload: dict[str, Any], token: str | None
    ) -> dict[str, Any]:
        return self._send("POST", "/items", token=token, json=payload)

    def list_reservations(
        self, token: str | None, item_id: int
    ) -> list[dict[str, Any]]:
        return self._send(
            "GET",
            "/reservations",
            token=token,
            params={"item_id": item_id},
        )

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={
                "item_id": item_id,
                "date_debut": date_debut.isoformat(),
                "date_fin": date_fin.isoformat(),
            },
        )

    def accept_reservation(
        self, token: str | None, reservation_id: int
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/accepter",
            token=token,
        )

    def reject_reservation(
        self, token: str | None, reservation_id: int
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/refuser",
            token=token,
        )

    def withdraw_reservation(
        self, token: str | None, reservation_id: int
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/retirer",
            token=token,
        )

    def update_reservation_statut(
        self, token: str | None, reservation_id: int, statut: str
    ) -> dict[str, Any]:
        return self._send(
            "PATCH",
            f"/reservations/{reservation_id}",
            token=token,
            json={"statut": statut},
        )

    def complete_reservation(
        self, token: str | None, reservation_id: int
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/cloturer",
            token=token,
        )

    def create_review(
        self,
        token: str | None,
        reservation_id: int,
        note: int,
        commentaire: str | None,
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
