#!/usr/bin/env python3
"""StokKu — a BoneStack app (skeleton v1.0.0).

Run:  python3 server.py        (then open http://127.0.0.1:8002)
Seed: python3 seed.py          (loads demo data)

App-specific route: POST /api/item/<id>/set-stock {"stock": n}
updates the stock and re-derives the status (low when below min_stock,
ok otherwise) — unless the item is 'ordered', which only 'receive' clears.
See .kiro/specs/stokku/design.md.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bones  # noqa: E402  (vendored skeleton core, identical in every app)
import config  # noqa: E402  (this app's spec, in code)


class StokKuHandler(bones.BoneHandler):
    def handle_extra(self, method, parts, body):
        if (method == "POST" and len(parts) == 4 and parts[0] == "api"
                and parts[1] == "item" and parts[3] == "set-stock"):
            row = self.store.get("item", int(parts[2]))
            if body.get("stock") is None:
                return 400, {"error": "stock is required"}
            stock = int(body["stock"])
            row = self.store.update_fields("item", row["id"], {"stock": stock})
            if row["status"] != "ordered":
                new_status = config.derive_status("item", row)
                row = self.store.set_status("item", row["id"], new_status)
            return 200, row
        return None


if __name__ == "__main__":
    cfg = dict(config.CONFIG)
    cfg["handler_class"] = StokKuHandler
    bones.serve(cfg, db_file=config.DB_FILE, static_dir="static")
