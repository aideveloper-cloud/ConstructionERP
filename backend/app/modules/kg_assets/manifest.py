"""K Garden company assets module manifest."""

from app.core.module_loader import ModuleManifest

manifest = ModuleManifest(
    name="oe_kg_assets",
    version="1.0.0",
    display_name="Company Assets (K Garden)",
    description=(
        "Company assets in one register: staff phone lines (number, network, monthly fee), company vehicles "
        "(plate, chassis, user, spare key, Fleet Card, GPS) and tools / consumables (quantity, photo and a "
        "physical check status: complete, incomplete, not checked, needs re-check, with a note)."
    ),
    author="K Garden",
    category="business",
    depends=["oe_users"],
    auto_install=True,
    enabled=True,
)
