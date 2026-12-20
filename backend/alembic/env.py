from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", settings.database_url)
target_metadata = Base.metadata

# PostgreSQL stocke l'expression de cet index avec des parenthèses que SQLAlchemy
# n'écrit pas : la comparaison d'autogenerate y verrait une différence qui n'en
# est pas une. L'index est vérifié par EXPLAIN sur la base migrée.
INDEX_EXCLUS_DE_LA_COMPARAISON = {"items_recherche_trgm_idx"}


def include_object(object, name, type_, reflected, compare_to):
    # Exclu seulement s'il existe des deux côtés (modèle et base) : un index
    # manquant ou en trop reste signalé par autogenerate et alembic check.
    return not (
        type_ == "index"
        and name in INDEX_EXCLUS_DE_LA_COMPARAISON
        and compare_to is not None
    )


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_object=include_object,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
