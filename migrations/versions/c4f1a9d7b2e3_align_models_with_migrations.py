"""align models with migrations

Issue #5: parts of ``db/models.py`` were never created by any migration, so a
database built exclusively with ``alembic upgrade head`` failed on ORM INSERTs.

Fields the application actually uses are created here:

* ``users.language`` — read/written by ``db.crud.update_user_language`` and the
  i18n helpers.
* ``document_types.created_at`` — audit timestamp present in the model.
* ``order_items.created_at`` — created by the initial revision, so it is only
  added here when missing (databases bootstrapped with ``create_all()`` before
  this alignment never got the column).

Fields that nothing in the code base reads or writes are **not** created here;
they were dropped from the models instead of extending the schema:

* ``users.phone`` — personal data with no consumer (data minimisation, 152-FZ).
* ``document_types.description_uk`` / ``description_ru`` — unused.
* ``document_types.target_chat_id`` — unused, routing lives in ``ROUTING``.

Column lengths / nullability of existing columns were aligned in the models to
the values already present in the migration chain, so no DDL change is needed.

The revision is defensive (same approach as
``a1b2c3d4e5f6_remove_personal_data_fields``): columns, indexes and tables are
checked before being touched, so the migration stays idempotent when a database
already carries part of this schema. It is *not* a general repair tool for
databases bootstrapped with ``create_all()`` before revisions 2–4 were applied —
those must be recreated with ``alembic upgrade head`` (see ``docs/DB_SCHEMA.md``).

Revision ID: c4f1a9d7b2e3
Revises: 5a6b7c8d9e0f
Create Date: 2026-12-02 12:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c4f1a9d7b2e3"
down_revision: Union[str, Sequence[str], None] = "5a6b7c8d9e0f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Duplicate indexes created by the initial revision: they duplicate the implicit
# index of a PRIMARY KEY or UNIQUE constraint, so they only cost writes/space.
# (index name, table, columns, unique)
DUPLICATE_INDEXES: tuple[tuple[str, str, tuple[str, ...], bool], ...] = (
    ("ix_users_id", "users", ("id",), False),
    ("ix_document_types_id", "document_types", ("id",), False),
    ("ix_document_types_code", "document_types", ("code",), True),
    ("ix_orders_id", "orders", ("id",), False),
    ("ix_orders_order_id", "orders", ("order_id",), True),
    ("ix_order_items_id", "order_items", ("id",), False),
)


def _existing_columns(table_name: str) -> set[str]:
    """Return the column names currently present in *table_name*."""
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table_name)}


def _existing_indexes(table_name: str) -> set[str]:
    """Return the index names currently present in *table_name*."""
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    names: set[str] = set()
    for index in inspector.get_indexes(table_name):
        index_name = index.get("name")
        if index_name:
            names.add(index_name)
    return names


def upgrade() -> None:
    """Create the columns the ORM relies on and drop duplicate indexes."""
    if "language" not in _existing_columns("users"):
        with op.batch_alter_table("users", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "language",
                    sa.String(length=10),
                    nullable=False,
                    server_default="en",
                )
            )

    if "created_at" not in _existing_columns("document_types"):
        with op.batch_alter_table("document_types", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "created_at",
                    sa.DateTime(),
                    nullable=False,
                    server_default=sa.text("CURRENT_TIMESTAMP"),
                )
            )

    if "created_at" not in _existing_columns("order_items"):
        with op.batch_alter_table("order_items", schema=None) as batch_op:
            batch_op.add_column(
                sa.Column(
                    "created_at",
                    sa.DateTime(),
                    nullable=False,
                    server_default=sa.text("CURRENT_TIMESTAMP"),
                )
            )

    for index_name, table_name, _, _ in DUPLICATE_INDEXES:
        if index_name in _existing_indexes(table_name):
            op.drop_index(index_name, table_name=table_name)


def downgrade() -> None:
    """Recreate the duplicate indexes and drop the columns of this revision."""
    for index_name, table_name, columns, unique in DUPLICATE_INDEXES:
        if index_name in _existing_indexes(table_name):
            continue
        op.create_index(index_name, table_name, list(columns), unique=unique)

    with op.batch_alter_table("order_items", schema=None) as batch_op:
        batch_op.drop_column("created_at")

    with op.batch_alter_table("document_types", schema=None) as batch_op:
        batch_op.drop_column("created_at")

    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("language")
