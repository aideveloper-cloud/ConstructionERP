"""K Garden company assets: ``oe_kg_asset`` (phone lines, vehicles, tools and consumables).

The app also builds it with create_all at startup; this keeps alembic's chain complete. Idempotent.

Revision ID: v70_kg_assets
Revises: v69_user_must_change_password
"""

import sqlalchemy as sa
from alembic import op

revision = "v70_kg_assets"
down_revision = "v69_user_must_change_password"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("oe_kg_asset"):
        return
    op.create_table(
        "oe_kg_asset",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("kind", sa.String(20), nullable=False, index=True),
        sa.Column("name", sa.String(500), nullable=False),
        sa.Column("category", sa.String(100)),
        sa.Column("code", sa.String(100), index=True),
        sa.Column("description", sa.Text()),
        sa.Column("quantity", sa.Numeric(18, 4)),
        sa.Column("check_status", sa.String(30), nullable=False, server_default="not_checked"),
        sa.Column("recheck", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("note", sa.Text()),
        sa.Column("attributes", sa.JSON(), nullable=False),
        sa.Column("photo", sa.String(200)),
        sa.Column("source_ref", sa.String(200), unique=True),
        sa.Column("updated_by", sa.String(36)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_kg_asset_kind_category", "oe_kg_asset", ["kind", "category"])


def downgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("oe_kg_asset"):
        op.drop_table("oe_kg_asset")
