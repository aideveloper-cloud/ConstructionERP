"""K Garden company assets: who may see and change them."""

from app.core.permissions import Role, permission_registry


def register_kg_assets_permissions() -> None:
    permission_registry.register_module_permissions(
        "kg_assets",
        {
            "kg_assets.read": Role.VIEWER,     # everyone signed in sees the register (as in the earlier app)
            "kg_assets.update": Role.EDITOR,   # check status, quantity, note, photo, details
            "kg_assets.create": Role.EDITOR,
            "kg_assets.delete": Role.MANAGER,
        },
    )
