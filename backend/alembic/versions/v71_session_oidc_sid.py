"""K Garden: ``oe_users_session.oidc_sid`` - the Keycloak session a login came from, so Keycloak's
back-channel logout can end it. Idempotent.

Revision ID: v71_session_oidc_sid
Revises: v70_kg_assets
"""

import sqlalchemy as sa
from alembic import op

revision = "v71_session_oidc_sid"
down_revision = "v70_kg_assets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    cols = {c["name"] for c in sa.inspect(op.get_bind()).get_columns("oe_users_session")}
    if "oidc_sid" not in cols:
        op.add_column("oe_users_session", sa.Column("oidc_sid", sa.String(64), nullable=True))
        op.create_index("ix_oe_users_session_oidc_sid", "oe_users_session", ["oidc_sid"])


def downgrade() -> None:
    op.drop_index("ix_oe_users_session_oidc_sid", table_name="oe_users_session")
    op.drop_column("oe_users_session", "oidc_sid")
