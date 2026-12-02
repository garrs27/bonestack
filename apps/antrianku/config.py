"""AntrianKu — queue & appointment board for a barbershop / small clinic.

App A of the BoneStack Skeleton Crew entry. The spec lives in
.kiro/specs/antrianku/ (requirements/design/tasks); this file IS the spec,
in code. The bones never change; only this file decides what the app is.
"""

APP_NAME = "AntrianKu"
SHOP_NAME = "Barbershop Garrs"
PORT = 8001
DB_FILE = "data.db"

ENTITIES = {
    "customer": {
        "fields": {
            "name": ("TEXT", True),
            "phone": ("TEXT", False),
            "service": ("TEXT", False),
            "number": ("INTEGER", False),
            "station": ("TEXT", False),
        },
        "initial_status": "waiting",
    },
}

# (from_status, action) -> (to_status, outbox_template_name or None)
WORKFLOW = {
    "customer": {
        ("waiting", "call"): ("called", "called"),
        ("called", "serve"): ("serving", None),
        ("serving", "finish"): ("done", None),
        ("waiting", "cancel"): ("cancelled", None),
        ("called", "cancel"): ("cancelled", None),
    },
}

OUTBOX_TEMPLATES = {
    "called": ("Halo {name}, giliran kamu nomor {number} di {shop} — "
               "silakan ke {station}. Balas OK kalau sudah di jalan."),
}


def _today(rows):
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).date().isoformat()
    return [r for r in rows if (r.get("created_at") or "")[:10] == today]


def before_create(entity, fields, store):
    """Assign the next queue number for today (REQ-ANT-1)."""
    if entity == "customer" and not fields.get("number"):
        numbers = [r["number"] for r in _today(store.list("customer"))
                   if r.get("number")]
        fields["number"] = (max(numbers) + 1) if numbers else 1
    if entity == "customer" and not fields.get("station"):
        fields["station"] = "Kursi 1"
    return fields


def extra_dashboard(store):
    """REQ-ANT-4: now-serving number + today's done count."""
    rows = _today(store.list("customer"))
    serving = [r for r in rows if r["status"] == "serving"]
    now_serving = serving[0]["number"] if serving else None
    if now_serving is None:
        called = [r for r in rows if r["status"] == "called"]
        now_serving = called[-1]["number"] if called else None
    return {
        "now_serving": now_serving,
        "done_today": len([r for r in rows if r["status"] == "done"]),
        "waiting_today": len([r for r in rows if r["status"] == "waiting"]),
    }


CONFIG = {
    "APP_NAME": APP_NAME,
    "SHOP_NAME": SHOP_NAME,
    "PORT": PORT,
    "DB_FILE": DB_FILE,
    "ENTITIES": ENTITIES,
    "WORKFLOW": WORKFLOW,
    "OUTBOX_TEMPLATES": OUTBOX_TEMPLATES,
    "before_create": before_create,
    "extra_dashboard": extra_dashboard,
}
