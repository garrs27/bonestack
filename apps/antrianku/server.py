#!/usr/bin/env python3
"""Antrianku — a BoneStack app (skeleton v1.0.0).

Run:  python3 server.py        (then open http://127.0.0.1:8001)
Seed: python3 seed.py          (loads demo data)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bones  # noqa: E402  (vendored skeleton core, identical in every app)
import config  # noqa: E402  (this app's spec, in code)

if __name__ == "__main__":
    bones.serve(config.CONFIG, db_file=config.DB_FILE, static_dir="static")
