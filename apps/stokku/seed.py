#!/usr/bin/env python3
"""Seed StokKu with 8 realistic warung items, 3 below minimum (REQ-STK-5).

Run:  python3 seed.py        (from apps/stokku/)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bones  # noqa: E402
import config  # noqa: E402

ITEMS = [
    {"name": "Kopi Sachet", "sku": "WRG-001", "stock": 48, "min_stock": 24, "price": 1500},
    {"name": "Gula Pasir 1kg", "sku": "WRG-002", "stock": 6, "min_stock": 10, "price": 17500},
    {"name": "Minyak Goreng 1L", "sku": "WRG-003", "stock": 4, "min_stock": 8, "price": 38000},
    {"name": "Mie Instan", "sku": "WRG-004", "stock": 120, "min_stock": 36, "price": 3500},
    {"name": "Teh Botol", "sku": "WRG-005", "stock": 24, "min_stock": 12, "price": 5000},
    {"name": "Rokok Filter", "sku": "WRG-006", "stock": 2, "min_stock": 10, "price": 25000},
    {"name": "Sabun Mandi", "sku": "WRG-007", "stock": 18, "min_stock": 6, "price": 4500},
    {"name": "Beras 5kg", "sku": "WRG-008", "stock": 9, "min_stock": 4, "price": 65000},
]


def main():
    store = bones.Store(config.DB_FILE, config.CONFIG)
    for it in ITEMS:
        row = store.create("item", it)
        flag = "  <-- LOW" if row["status"] == "low" else ""
        print(f"{row['name']:<16} stok {row['stock']:>3} (min {row['min_stock']:>2}) — {row['status']}{flag}")
    print(f"Seeded {len(ITEMS)} items (3 low). Run: python3 server.py")


if __name__ == "__main__":
    main()
