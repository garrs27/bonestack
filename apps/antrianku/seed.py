#!/usr/bin/env python3
"""Seed AntrianKu with 6 realistic demo customers (REQ-ANT-5).

Run:  python3 seed.py        (from apps/antrianku/)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bones  # noqa: E402
import config  # noqa: E402

CUSTOMERS = [
    {"name": "Budi Santoso", "phone": "081234567001", "service": "Cukur + Pijat"},
    {"name": "Agus Wijaya", "phone": "081234567002", "service": "Cukur"},
    {"name": "Slamet Riyadi", "phone": "081234567003", "service": "Semir + Cukur"},
    {"name": "Joko Prasetyo", "phone": "081234567004", "service": "Cukur Anak"},
    {"name": "Rudi Hartono", "phone": "081234567005", "service": "Cukur + Cuci"},
    {"name": "Dedi Kurniawan", "phone": "081234567006", "service": "Pijat Kepala"},
]


def main():
    store = bones.Store(config.DB_FILE, config.CONFIG)
    for c in CUSTOMERS:
        row = store.create("customer", c)
        print(f"#{row['number']:>2} {row['name']} — {row['service']} ({row['status']})")
    print(f"Seeded {len(CUSTOMERS)} customers. Run: python3 server.py")


if __name__ == "__main__":
    main()
