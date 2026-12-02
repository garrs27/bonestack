"""Tests for AntrianKu (App A). Covers .kiro/specs/antrianku requirements."""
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
bones = _load("antrianku_bones", os.path.join(_ROOT, "apps", "antrianku", "bones.py"))
config = _load("antrianku_config", os.path.join(_ROOT, "apps", "antrianku", "config.py"))


class AntrianKuTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = bones.Store(os.path.join(self.tmp, "test.db"), config.CONFIG)

    def test_queue_numbers_sequence(self):
        a = self.store.create("customer", {"name": "A", "service": "Cukur"})
        b = self.store.create("customer", {"name": "B", "service": "Cukur"})
        c = self.store.create("customer", {"name": "C", "service": "Cukur"})
        self.assertEqual((a["number"], b["number"], c["number"]), (1, 2, 3))

    def test_default_station(self):
        row = self.store.create("customer", {"name": "A"})
        self.assertEqual(row["station"], "Kursi 1")

    def test_illegal_done_to_waiting_rejected(self):
        row = self.store.create("customer", {"name": "A"})
        self.store.transition("customer", row["id"], "call")
        self.store.transition("customer", row["id"], "serve")
        self.store.transition("customer", row["id"], "finish")
        with self.assertRaises(ValueError):
            self.store.transition("customer", row["id"], "call")
        self.assertEqual(
            self.store.get("customer", row["id"])["status"], "done")

    def test_call_queues_your_turn_message(self):
        row = self.store.create("customer", {"name": "Budi", "service": "Cukur"})
        self.store.transition("customer", row["id"], "call")
        outbox = self.store.outbox_list()
        self.assertEqual(len(outbox), 1)
        self.assertIn("Budi", outbox[0]["message"])
        self.assertIn("nomor 1", outbox[0]["message"])
        self.assertIn("Barbershop Garrs", outbox[0]["message"])

    def test_no_message_for_other_transitions(self):
        row = self.store.create("customer", {"name": "A"})
        self.store.transition("customer", row["id"], "cancel")
        self.assertEqual(self.store.outbox_list(), [])

    def test_dashboard_shape(self):
        self.store.create("customer", {"name": "A"})
        self.store.create("customer", {"name": "B"})
        dash = self.store.dashboard()
        self.assertEqual(dash["waiting_today"], 2)
        self.assertEqual(dash["done_today"], 0)
        self.assertIsNone(dash["now_serving"])


if __name__ == "__main__":
    unittest.main()
