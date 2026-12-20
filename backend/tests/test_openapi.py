import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.mark.parametrize(
    ("method", "path", "error_codes"),
    [
        ("get", "/items", []),
        ("post", "/items", [401]),
        ("get", "/items/{item_id}", [404]),
        ("put", "/items/{item_id}", [401, 403, 404]),
        ("patch", "/items/{item_id}", [401, 403, 404]),
        ("delete", "/items/{item_id}", [401, 403, 404, 409]),
        ("get", "/reservations", [401]),
        ("get", "/stats", [401]),
        ("post", "/reservations", [401, 403, 404, 409]),
        ("get", "/reservations/{reservation_id}", [401, 404]),
        ("patch", "/reservations/{reservation_id}", [401, 403, 404, 409]),
        (
            "post",
            "/reservations/{reservation_id}/annuler",
            [401, 403, 404, 409],
        ),
        (
            "post",
            "/reservations/{reservation_id}/accepter",
            [401, 403, 404, 409],
        ),
        (
            "post",
            "/reservations/{reservation_id}/refuser",
            [401, 403, 404, 409],
        ),
        (
            "post",
            "/reservations/{reservation_id}/retirer",
            [401, 403, 404, 409],
        ),
        (
            "post",
            "/reservations/{reservation_id}/cloturer",
            [401, 403, 404, 409],
        ),
        (
            "post",
            "/reservations/{reservation_id}/avis",
            [401, 403, 404, 409],
        ),
        ("post", "/auth/register", [409]),
        ("post", "/auth/login", [401]),
        ("get", "/auth/me", [401]),
    ],
)
def test_openapi_documente_les_erreurs(method, path, error_codes):
    client = TestClient(app)

    openapi = client.get("/openapi.json").json()
    documented_responses = openapi["paths"][path][method]["responses"]

    for error_code in error_codes:
        response = documented_responses[str(error_code)]
        schema = response["content"]["application/json"]["schema"]
        assert schema["$ref"] == "#/components/schemas/ErreurRead"


def test_openapi_documente_l_en_tete_x_total_count():
    client = TestClient(app)

    openapi = client.get("/openapi.json").json()
    reponse_200 = openapi["paths"]["/items"]["get"]["responses"]["200"]

    en_tete = reponse_200["headers"]["X-Total-Count"]
    assert en_tete["schema"]["type"] == "integer"
    assert en_tete["description"]
