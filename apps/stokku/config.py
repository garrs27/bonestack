"""StokKu — warung / small-shop inventory with low-stock alerts.

App B of the BoneStack Skeleton Crew entry. The spec lives in
.kiro/specs/stokku/ (requirements/design/tasks); this file IS the spec,
in code. The bones never change; only this file decides what the app is.
"""

APP_NAME = "StokKu"
SHOP_NAME = "Warung Garrs"
PORT = 8002
DB_FILE = "data.db"

ENTITIES = {
    "item": {
        "fields": {
            "name": ("TEXT", True),
            "sku": ("TEXT", False),
            "stock": ("INTEGER", False),
            "min_stock": ("INTEGER", False),
            "price": ("REAL", False),
        },
        "initial_status": "ok",  # refined by derive_status below
    },
}

# (from_status, action) -> (to_status, outbox_template_name or None)
WORKFLOW = {
    "item": {
        ("ok", "flag-low"): ("low", None),
        ("low", "order"): ("ordered", "order"),
        ("ordered", "receive"): ("ok", None),
        ("low", "restock"): ("ok", None),
    },
}

OUTBOX_TEMPLATES = {
    "order": ("ORDER: {name} ({sku}) — stok {stock}, minimal {min_stock}. "
              "Tolong kirim {qty}."),
}


def derive_status(entity, fields):
    """REQ-STK-1: an item created below its minimum stock starts as 'low'."""
    if entity != "item":
        return None
    stock = fields.get("stock") or 0
    minimum = fields.get("min_stock") or 0
    return "low" if stock < minimum else "ok"


def template_context(entity, row, to_status):
    """REQ-STK-3: order quantity = enough to reach 2x minimum stock."""
    if entity != "item":
        return {}
    stock = row.get("stock") or 0
    minimum = row.get("min_stock") or 0
    return {"qty": max(minimum * 2 - stock, 1)}


def extra_dashboard(store):
    """REQ-STK-4: low count + total inventory value."""
    items = store.list("item")
    low_count = len([i for i in items if i["status"] == "low"])
    value = sum((i.get("stock") or 0) * (i.get("price") or 0) for i in items)
    return {"low_count": low_count, "inventory_value": round(value, 2)}


CONFIG = {
    "APP_NAME": APP_NAME,
    "SHOP_NAME": SHOP_NAME,
    "PORT": PORT,
    "DB_FILE": DB_FILE,
    "ENTITIES": ENTITIES,
    "WORKFLOW": WORKFLOW,
    "OUTBOX_TEMPLATES": OUTBOX_TEMPLATES,
    "derive_status": derive_status,
    "template_context": template_context,
    "extra_dashboard": extra_dashboard,
}
