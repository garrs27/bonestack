"""Tests for StokKu (App B). Covers .kiro/specs/stokku requirements."""
import importlib.util
import os
import tempfile
import unittest


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_ROOT = os.path.join(os.path.dirname(__file__), "..")
bones = _load("stokku_bones", os.path.join(_ROOT, "apps", "stokku", "bones.py"))
config = _load("stokku_config", os.path.join(_ROOT, "apps", "stokku", "config.py"))


class StokKuTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = bones.Store(os.path.join(self.tmp, "test.db"), config.CONFIG)

    def test_derived_initial_status_low(self):
        row = self.store.create("item", {"name": "Gula", "sku": "G1",
                                         "stock": 3, "min_stock": 10, "price": 1000})
        self.assertEqual(row["status"], "low")

    def test_derived_initial_status_ok(self):
        row = self.store.create("item", {"name": "Kopi", "sku": "K1",
                                         "stock": 50, "min_stock": 10, "price": 1000})
        self.assertEqual(row["status"], "ok")

    def test_illegal_ok_to_ordered_rejected(self):
        row = self.store.create("item", {"name": "Kopi", "sku": "K1",
                                         "stock": 50, "min_stock": 10, "price": 1000})
        with self.assertRaises(ValueError):
            self.store.transition("item", row["id"], "order")
        self.assertEqual(self.store.get("item", row["id"])["status"], "ok")

    def test_order_message_qty_math(self):
        # stock 3, min 10 -> qty = max(10*2 - 3, 1) = 17
        row = self.store.create("item", {"name": "Gula", "sku": "G1",
                                         "stock": 3, "min_stock": 10, "price": 1000})
        self.store.transition("item", row["id"], "order")
        outbox = self.store.outbox_list()
        self.assertEqual(len(outbox), 1)
        self.assertIn("Gula", outbox[0]["message"])
        self.assertIn("G1", outbox[0]["message"])
        self.assertIn("17", outbox[0]["message"])

    def test_receive_clears_ordered(self):
        row = self.store.create("item", {"name": "Gula", "sku": "G1",
                                         "stock": 3, "min_stock": 10, "price": 1000})
        self.store.transition("item", row["id"], "order")
        row = self.store.transition("item", row["id"], "receive")
        self.assertEqual(row["status"], "ok")

    def test_set_stock_rederives_status(self):
        row = self.store.create("item", {"name": "Kopi", "sku": "K1",
                                         "stock": 50, "min_stock": 10, "price": 1000})
        self.store.update_fields("item", row["id"], {"stock": 5})
        row = self.store.set_status(
            "item", row["id"], config.derive_status("item", {"stock": 5, "min_stock": 10}))
        self.assertEqual(row["status"], "low")

    def test_dashboard_value(self):
        self.store.create("item", {"name": "A", "sku": "A1",
                                   "stock": 10, "min_stock": 2, "price": 1000})
        self.store.create("item", {"name": "B", "sku": "B1",
                                   "stock": 3, "min_stock": 5, "price": 2000})
        dash = self.store.dashboard()
        self.assertEqual(dash["inventory_value"], 16000)
        self.assertEqual(dash["low_count"], 1)


if __name__ == "__main__":
    unittest.main()
