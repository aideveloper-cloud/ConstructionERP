"""Admin-set passwords must be replaced: ``oe_users_user.must_change_password``.

Set when an admin chose the password (a new account, an IT reset); the person
has to pick their own before doing anything else. Existing accounts start
cleared. Added only when missing, so a database the boot-time column healer
already touched upgrades cleanly.

Revision ID: v69_user_must_change_password
Revises: v68_payment_withholding_tax
"""

import sqlalchemy as sa
from alembic import op

revision = "v69_user_must_change_password"
down_revision = "v68_payment_withholding_tax"
branch_labels = None
depends_on = None

_TABLE = "oe_users_user"
_COLUMN = "must_change_password"


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(_TABLE):
        return
    if _COLUMN not in {c["name"] for c in inspector.get_columns(_TABLE)}:
        op.add_column(_TABLE, sa.Column(_COLUMN, sa.Boolean(), nullable=False, server_default="0"))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(_TABLE):
        return
    if _COLUMN in {c["name"] for c in inspector.get_columns(_TABLE)}:
        op.drop_column(_TABLE, _COLUMN)
