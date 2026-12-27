"""Tests for issue #7: app initialization on Alembic-created database.

``init_db()`` must work on a schema built exclusively by
``alembic upgrade head`` without relying on
``Base.metadata.create_all()``.  Before the alignment
migration (c4f1a9d7b2e3), ``init_db()`` would fail with ``OperationalError``
because ORM inserts referenced columns (e.g. ``users.language``) that no
migration had created.

These tests build a database using only the Alembic chain and then exercise
``init_db()`` / ``init_default_document_types()`` against it.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import config as app_config
from db import crud as db_crud
from db.crud import init_db
from db.models import DocumentType

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def _alembic_config(db_url: str) -> AlembicConfig:
    cfg = AlembicConfig(str(ALEMBIC_INI))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _to_async_url(db_url: str) -> str:
    return db_url.replace("sqlite://", "sqlite+aiosqlite://", 1)


def _upgrade(db_url: str, revision: str = "head") -> None:
    command.upgrade(_alembic_config(db_url), revision)


@pytest.fixture
def alembic_only_db_url(tmp_path, monkeypatch) -> str:
    """Build a SQLite database using only ``alembic upgrade head``.

    Patches ``config.DATABASE_URL`` so the migration env does not touch the
    real ``bot.db``.  Returns a sync SQLAlchemy URL of the migrated database.
    """
    db_url = f"sqlite:///{tmp_path / 'init_db_alembic.db'}"
    monkeypatch.setattr(app_config, "DATABASE_URL", db_url)
    _upgrade(db_url)
    return db_url


@pytest.fixture
def alembic_session_factory(alembic_only_db_url: str):
    """Create an async session factory bound to the Alembic-only test database.

    Also monkeypatches ``db.crud.AsyncSessionLocal`` so that ``init_db()``
    (which uses the module-level factory) operates on the test database
    instead of the real ``bot.db``.
    """
    async_engine = create_async_engine(_to_async_url(alembic_only_db_url))
    session_factory = async_sessionmaker(async_engine, expire_on_commit=False)

    original_factory = db_crud.AsyncSessionLocal
    db_crud.AsyncSessionLocal = session_factory
    try:
        yield session_factory
    finally:
        db_crud.AsyncSessionLocal = original_factory
        import asyncio

        try:
            asyncio.run(async_engine.dispose())
        except Exception:
            pass


@pytest.mark.asyncio
async def test_init_db_works_on_alembic_only_schema(
    alembic_session_factory,
) -> None:
    """Regression test for issue #7.

    Builds the schema exclusively via ``alembic upgrade head`` (no
    ``create_all``), then runs ``init_db()`` and verifies default document
    types are inserted and readable.
    """
    # Run init_db against the Alembic-only schema (uses patched factory).
    await init_db()

    # Verify default document types were inserted.
    async with alembic_session_factory() as session:
        result = await session.execute(select(DocumentType))
        rows = result.scalars().all()

    assert len(rows) > 0, "init_db() should insert default document types"
    codes = {dt.code for dt in rows}
    assert codes, "at least one document type code must be present"


@pytest.mark.asyncio
async def test_init_default_document_types_idempotent_on_alembic_schema(
    alembic_session_factory,
) -> None:
    """Calling ``init_db()`` twice on the same Alembic schema must be safe.

    ``init_default_document_types`` skips existing types, so a second run must
    not duplicate rows or raise.
    """
    await init_db()
    await init_db()  # second run — must be idempotent

    async with alembic_session_factory() as session:
        result = await session.execute(select(DocumentType))
        rows = result.scalars().all()

    assert len(rows) > 0
    # All codes must be unique — no duplicates from the second run.
    codes = [dt.code for dt in rows]
    assert len(codes) == len(
        set(codes)
    ), "duplicate document types after second init_db()"
