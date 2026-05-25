import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# Ensure backend/ is on the path so we can import app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models and Base metadata for autogenerate support
from app.db.base import Base  # noqa: E402
import app.models  # noqa: E402 — registers all models on Base.metadata

target_metadata = Base.metadata

# Import settings and set the DB URL from env (falling back to alembic.ini value)
# We prefer the config value to avoid needing env vars on every migration run.
# If you want to override, set sqlalchemy.url in alembic.ini or set DATABASE_URL env var.
import os  # noqa: E402

_db_url_from_settings = None
try:
    # Try reading from app settings as a fallback
    from app.core.config import settings
    _db_url_from_settings = settings.database_url
except Exception:
    pass

# Override sqlalchemy.url if the ini file still has a placeholder
_ini_url = config.get_main_option("sqlalchemy.url")
if _ini_url is None or _ini_url.startswith("driver://"):
    if _db_url_from_settings:
        config.set_main_option("sqlalchemy.url", _db_url_from_settings)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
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
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()