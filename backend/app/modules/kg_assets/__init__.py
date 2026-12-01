"""K Garden company assets: staff phone lines, company vehicles, tools and consumables with check status.

One table (``oe_kg_asset``) for the three kinds, each with a photo kept under the data directory. Brought in
from K Garden's earlier asset app (thaieurosteel.vercel.app) and shown by the asset page that replaces the
machinery-and-equipment menu; the Equipment & Fleet module (maintenance, inspections) stays as it is.
"""


async def on_startup() -> None:
    from app.modules.kg_assets.permissions import register_kg_assets_permissions

    register_kg_assets_permissions()
