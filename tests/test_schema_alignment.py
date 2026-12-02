"""Schema alignment tests for issue #5 (SQLAlchemy models ↔ Alembic migrations).

The database schema must be reproducible with ``alembic upgrade head`` alone.
``Base.metadata.create_all`` is a development convenience, not the source of
truth, so every test here builds its database exclusively from the migration
chain and then verifies that:

* the migration chain has exactly one head and the database sits on it;
* the ORM models insert and read rows without "no such column" errors;
* Alembic autogenerate reports no difference between the migrated schema and
  the models (``Alembic is the single schema source of truth``);
* the agreed target schema (``docs/DB_SCHEMA.md``) is actually created and no
  personal-data columns were (re)introduced;
* the chain can be rolled back to ``base`` and re-applied on top of existing
  data.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config as AlembicConfig
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import config as app_config
from db.models import Base, DocumentType, Order, OrderItem, User

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"

# Revision that predates the models ↔ migrations alignment (issue #5).
PRE_ALIGNMENT_REVISION = "5a6b7c8d9e0f"

# Columns that must never come back without an explicit product/privacy
# decision (see ``a1b2c3d4e5f6_remove_personal_data_fields`` and
# ``docs/DB_SCHEMA.md``).
PERSONAL_DATA_COLUMNS = (
    "passport_number",
    "inn",
    "snils",
    "registration_address",
    "date_of_birth",
    "phone",
)


def _alembic_config(db_url: str) -> AlembicConfig:
    """Return an Alembic config bound to *db_url* and this repository."""
    cfg = AlembicConfig(str(ALEMBIC_INI))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _to_async_url(db_url: str) -> str:
    """Convert a sync SQLite URL into its ``aiosqlite`` counterpart."""
    return db_url.replace("sqlite://", "sqlite+aiosqlite://", 1)


def _upgrade(db_url: str, revision: str = "head") -> None:
    """Apply the migration chain up to *revision* on *db_url*."""
    command.upgrade(_alembic_config(db_url), revision)


def _columns(db_url: str, table: str) -> dict:
    """Return ``{column_name: column_info}`` for *table* in *db_url*."""
    engine = create_engine(db_url)
    try:
        columns = inspect(engine).get_columns(table)
    finally:
        engine.dispose()
    return {column["name"]: column for column in columns}


@pytest.fixture
def migrated_db_url(tmp_path, monkeypatch) -> str:
    """Build a SQLite database using only ``alembic upgrade head``.

    ``migrations/env.py`` overrides ``sqlalchemy.url`` with
    ``config.DATABASE_URL``, so that module attribute is patched too — this
    keeps the bot's real ``bot.db`` out of the test.

    Returns:
        Sync SQLAlchemy URL of the migrated temporary database.
    """
    db_url = f"sqlite:///{tmp_path / 'schema_alignment.db'}"
    monkeypatch.setattr(app_config, "DATABASE_URL", db_url)
    _upgrade(db_url)
    return db_url


def test_migration_chain_has_single_head_and_database_is_on_it(migrated_db_url):
    """Verify the chain has one head and the migrated database reached it."""
    script = ScriptDirectory.from_config(_alembic_config(migrated_db_url))
    heads = script.get_heads()
    assert len(heads) == 1, f"migration chain must have a single head, got {heads}"

    engine = create_engine(migrated_db_url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            current_revision = context.get_current_revision()
    finally:
        engine.dispose()

    assert current_revision == heads[0]


def test_migrated_schema_matches_orm_metadata(migrated_db_url):
    """Verify autogenerate finds no drift between migrations and models."""
    engine = create_engine(migrated_db_url)
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            differences = compare_metadata(context, Base.metadata)
    finally:
        engine.dispose()

    assert differences == [], f"models and migrations drifted: {differences}"


def test_target_schema_contains_aligned_columns(migrated_db_url):
    """Verify the agreed target schema is created by the migration chain."""
    users = _columns(migrated_db_url, "users")
    document_types = _columns(migrated_db_url, "document_types")
    orders = _columns(migrated_db_url, "orders")
    order_items = _columns(migrated_db_url, "order_items")

    # Columns the application code relies on.
    assert users["language"]["nullable"] is False
    assert "created_at" in document_types
    assert "created_at" in order_items
    assert "currency" in orders
    assert "tracking_number" in orders

    # Nullability and lengths aligned with db/models.py.
    assert users["username"]["nullable"] is False
    assert document_types["name_en"]["nullable"] is False
    assert users["role"]["type"].length == 50
    assert orders["status"]["type"].length == 50
    assert orders["payment_method"]["type"].length == 50
    assert orders["delivery_phone"]["type"].length == 255
    assert orders["delivery_paczkomat"]["type"].length == 255


def test_personal_data_columns_are_absent_from_migrated_schema(migrated_db_url):
    """Verify no personal-data column is (re)introduced by any migration."""
    for table in ("users", "orders", "document_types"):
        table_columns = _columns(migrated_db_url, table)
        for column in PERSONAL_DATA_COLUMNS:
            assert column not in table_columns, f"{table}.{column} must not exist"


@pytest.mark.asyncio
async def test_orm_models_round_trip_on_migrated_schema(migrated_db_url):
    """Verify ORM INSERT/SELECT works on a schema built only by Alembic.

    Regression test for issue #5: before the alignment migration every ORM
    INSERT sent columns (``users.language``, ``document_types.created_at``)
    that the migration chain never created and failed with
    ``OperationalError: no such column``.
    """
    engine = create_async_engine(_to_async_url(migrated_db_url))
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_factory() as session:
            user = User(username="schema_alignment", chat_id=555)
            session.add(user)
            await session.flush()

            session.add_all(
                [
                    DocumentType(
                        code="poster_schema",
                        name_uk="Постер",
                        name_ru="Постер",
                        name_en="Poster",
                        price=100,
                    ),
                    Order(
                        order_id="ORDER_20261202_0001",
                        user_id=user.id,
                        total_price=100,
                        currency="EUR",
                        delivery_paczkomat="WAW01M",
                    ),
                ]
            )
            await session.flush()

            order = (
                await session.execute(
                    select(Order).where(Order.order_id == "ORDER_20261202_0001")
                )
            ).scalar_one()
            session.add(
                OrderItem(
                    order_id=order.id,
                    document_type="poster_schema",
                    quantity=1,
                    unit_price=100,
                )
            )
            await session.commit()

        async with session_factory() as session:
            stored_user = (await session.execute(select(User))).scalar_one()
            stored_type = (await session.execute(select(DocumentType))).scalar_one()
            stored_order = (await session.execute(select(Order))).scalar_one()
            stored_item = (await session.execute(select(OrderItem))).scalar_one()

        assert stored_user.language == "en"
        assert stored_type.created_at is not None
        assert stored_order.user_id == stored_user.id
        assert stored_order.currency == "EUR"
        assert stored_item.order_id == stored_order.id
        assert stored_item.created_at is not None
    finally:
        await engine.dispose()


def test_upgrade_from_previous_revision_backfills_user_language(tmp_path, monkeypatch):
    """Verify existing users receive the ``'en'`` default during the upgrade."""
    db_url = f"sqlite:///{tmp_path / 'schema_backfill.db'}"
    monkeypatch.setattr(app_config, "DATABASE_URL", db_url)
    _upgrade(db_url, PRE_ALIGNMENT_REVISION)

    engine = create_engine(db_url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO users (username, chat_id, role, created_at, "
                    "updated_at) VALUES ('legacy', 42, 'user', "
                    "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )

        _upgrade(db_url)

        with engine.connect() as connection:
            language = connection.execute(
                text("SELECT language FROM users WHERE username = 'legacy'")
            ).scalar_one()
    finally:
        engine.dispose()

    assert language == "en"


def test_downgrade_to_base_drops_every_table(tmp_path, monkeypatch):
    """Verify the whole chain (including this alignment revision) is reversible."""
    db_url = f"sqlite:///{tmp_path / 'schema_downgrade.db'}"
    monkeypatch.setattr(app_config, "DATABASE_URL", db_url)

    _upgrade(db_url)
    command.downgrade(_alembic_config(db_url), "base")

    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    assert tables == {"alembic_version"}
