from collections.abc import Iterator
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base, Item, Reservation, User


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if settings.test_database_url is None:
        raise RuntimeError("TEST_DATABASE_URL doit être défini pour les tests")
    engine = create_engine(settings.test_database_url)
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
        # Même SQL que la migration 363a6499aed3. L'index de recherche est
        # déclaré dans le modèle Item : create_all le crée après la fonction.
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent"))
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
        connection.execute(text(
            """
            CREATE OR REPLACE FUNCTION gearshare_normaliser(texte text)
            RETURNS text
            LANGUAGE sql
            IMMUTABLE
            PARALLEL SAFE
            STRICT
            AS $$
                SELECT lower(public.unaccent('public.unaccent'::regdictionary, texte))
            $$
            """
        ))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Une session par test, dans une transaction annulée à la fin."""
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE TABLE avis, reservations, items, users RESTART IDENTITY CASCADE")
        )
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, autoflush=False, autocommit=False)()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def raw_client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client_alice(db: Session, alice: User) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        test_client.headers.update(
            {"Authorization": f"Bearer {create_access_token(alice.id)}"}
        )
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client_bob(db: Session, bob: User) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        test_client.headers.update(
            {"Authorization": f"Bearer {create_access_token(bob.id)}"}
        )
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client_charlie(db: Session, third_user: User) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        test_client.headers.update(
            {"Authorization": f"Bearer {create_access_token(third_user.id)}"}
        )
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client(client_alice: TestClient) -> TestClient:
    return client_alice


@pytest.fixture
def alice(db: Session) -> User:
    user = User(
        email="alice@esiee.fr",
        display_name="Alice",
        password_hash="x",
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def bob(db: Session) -> User:
    user = User(
        email="bob@esiee.fr",
        display_name="Bob",
        password_hash="x",
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def third_user(db: Session) -> User:
    user = User(
        email="charlie@esiee.fr",
        display_name="Charlie",
        password_hash="x",
    )
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def objets_alice(db: Session, alice: User) -> list[Item]:
    objets = [
        Item(titre="Zèbre", owner_id=alice.id, tarif_jour=Decimal("8.50")),
        Item(titre="Alpha", owner_id=alice.id, tarif_jour=Decimal("10.50")),
        Item(titre="Alpha", owner_id=alice.id, tarif_jour=Decimal("0.01")),
        Item(titre="Beta", owner_id=alice.id, tarif_jour=Decimal("5.25")),
    ]
    db.add_all(objets)
    db.flush()
    return objets


@pytest.fixture
def item_velo(client: TestClient, alice: User) -> dict[str, Any]:
    """Un item déjà créé, renvoyé tel que l'API l'expose."""
    response = client.post("/items", json={
        "titre": "Vélo de ville",
        "description": "Trois vitesses",
        "tarif_jour": 8.5,
    })
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_active(
    db: Session, item_velo: dict[str, Any], bob: User
) -> dict[str, Any]:
    """Une réservation active de Bob sur item_velo, au format de l'API."""
    reservation = Reservation(
        item_id=item_velo["id"],
        borrower_id=bob.id,
        date_debut=date(2026, 10, 1),
        date_fin=date(2026, 10, 5),
        statut="active",
    )
    db.add(reservation)
    db.flush()
    return {
        "id": reservation.id,
        "item_id": reservation.item_id,
        "borrower_id": reservation.borrower_id,
        "date_debut": reservation.date_debut.isoformat(),
        "date_fin": reservation.date_fin.isoformat(),
        "statut": reservation.statut,
    }
