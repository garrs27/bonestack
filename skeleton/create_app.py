#!/usr/bin/env python3
"""BoneStack app generator — scaffold a new app from the skeleton.

Usage:
    python3 skeleton/create_app.py --name antrianku --port 8001

What it does (and only this):
  1. Creates apps/<name>/ with the skeleton vendored in verbatim:
     - bones.py (identical copy, same skeleton version)
     - static/bones.css (the shared design system)
  2. Writes a server.py that wires the app's config.py into bones.serve().
  3. Writes a config.py STUB with TODOs. The real config comes from the
     app's Kiro spec (.kiro/specs/<name>/): entities, workflow table,
     outbox templates. Fill the stub in, then run the app.

It never edits bones.py and never copies another app — an app is always
born from the skeleton (see .kiro/steering/structure.md).
"""

import argparse
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SERVER_TEMPLATE = '''#!/usr/bin/env python3
"""{{APP_NAME}} — a BoneStack app (skeleton v{{VERSION}}).

Run:  python3 server.py        (then open http://127.0.0.1:{{PORT}})
Seed: python3 seed.py          (loads demo data)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bones  # noqa: E402  (vendored skeleton core, identical in every app)
import config  # noqa: E402  (this app's spec, in code)

if __name__ == "__main__":
    bones.serve(config.CONFIG, db_file=config.DB_FILE, static_dir="static")
'''

CONFIG_STUB = '''"""{{APP_NAME}} — app config (the spec, in code).

Fill this in from .kiro/specs/{{NAME}}/requirements.md + design.md:
ENTITIES, WORKFLOW, OUTBOX_TEMPLATES. The bones never change; only this
file decides what the app IS.
"""

APP_NAME = "{{APP_NAME}}"
SHOP_NAME = "My Shop"
PORT = {{PORT}}
DB_FILE = "data.db"

ENTITIES = {
    # "thing": {
    #     "fields": {"name": ("TEXT", True), "note": ("TEXT", False)},
    #     "initial_status": "new",
    # },
}

# (from_status, action) -> (to_status, outbox_template_name or None)
WORKFLOW = {
    # "thing": {
    #     ("new", "start"): ("doing", None),
    #     ("doing", "finish"): ("done", None),
    # },
}

OUTBOX_TEMPLATES = {
    # "done": "Halo {name}, pesananmu sudah selesai.",
}

CONFIG = {
    "APP_NAME": APP_NAME,
    "SHOP_NAME": SHOP_NAME,
    "PORT": PORT,
    "DB_FILE": DB_FILE,
    "ENTITIES": ENTITIES,
    "WORKFLOW": WORKFLOW,
    "OUTBOX_TEMPLATES": OUTBOX_TEMPLATES,
}
'''


def main():
    ap = argparse.ArgumentParser(description="Scaffold a BoneStack app from the skeleton.")
    ap.add_argument("--name", required=True, help="app folder name, e.g. antrianku")
    ap.add_argument("--port", required=True, type=int, help="localhost port, e.g. 8001")
    args = ap.parse_args()

    app_dir = os.path.join(ROOT, "apps", args.name)
    if os.path.exists(app_dir):
        print(f"apps/{args.name} already exists — refusing to overwrite.")
        return 1

    # 1. Vendor the skeleton verbatim.
    os.makedirs(os.path.join(app_dir, "static"))
    shutil.copy(os.path.join(ROOT, "skeleton", "bones.py"),
                os.path.join(app_dir, "bones.py"))
    shutil.copy(os.path.join(ROOT, "skeleton", "static", "bones.css"),
                os.path.join(app_dir, "static", "bones.css"))

    # 2. server.py from template.
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "bones", os.path.join(ROOT, "skeleton", "bones.py"))
    bones = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bones)
    server_src = (SERVER_TEMPLATE
                  .replace("{{APP_NAME}}", args.name.capitalize())
                  .replace("{{VERSION}}", bones.VERSION)
                  .replace("{{PORT}}", str(args.port)))
    with open(os.path.join(app_dir, "server.py"), "w") as fh:
        fh.write(server_src)

    # 3. config.py stub from the app spec.
    config_src = (CONFIG_STUB
                  .replace("{{APP_NAME}}", args.name.capitalize())
                  .replace("{{NAME}}", args.name)
                  .replace("{{PORT}}", str(args.port)))
    with open(os.path.join(app_dir, "config.py"), "w") as fh:
        fh.write(config_src)

    print(f"Scaffolded apps/{args.name}/ — now fill in config.py from "
          f".kiro/specs/{args.name}/ and run: cd apps/{args.name} && python3 server.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
