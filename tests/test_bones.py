"""Tests for the BoneStack skeleton core (bones.py).

Covers .kiro/specs/bonestack-core requirements: CRUD (REQ-CORE-1), closed
workflow (REQ-CORE-2), outbox (REQ-CORE-3), dashboard (REQ-CORE-4).
Run: python3 -m unittest discover -s tests -v
"""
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
bones = _load("bones_core", os.path.join(_ROOT, "skeleton", "bones.py"))

SAMPLE_CONFIG = {
    "APP_NAME": "TestApp",
    "SHOP_NAME": "Test Shop",
    "PORT": 8999,
    "DB_FILE": ":memory:",
    "ENTITIES": {
        "task": {
            "fields": {"title": ("TEXT", True), "note": ("TEXT", False)},
            "initial_status": "new",
        },
    },
    "WORKFLOW": {
        "task": {
            ("new", "start"): ("doing", None),
            ("doing", "finish"): ("done", "done"),
            ("new", "drop"): ("dropped", None),
        },
    },
    "OUTBOX_TEMPLATES": {
        "done": "Halo {title}, tugasmu sudah selesai di {shop}.",
    },
}


class BonesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = bones.Store(os.path.join(self.tmp, "test.db"), SAMPLE_CONFIG)

    def test_crud_round_trip(self):
        row = self.store.create("task", {"title": "Potong rambut"})
        self.assertEqual(row["status"], "new")
        self.assertEqual(row["title"], "Potong rambut")
        listed = self.store.list("task")
        self.assertEqual(len(listed), 1)
        self.assertEqual(self.store.get("task", row["id"])["title"], "Potong rambut")
        self.store.delete("task", row["id"])
        self.assertEqual(self.store.list("task"), [])

    def test_create_requires_required_field(self):
        with self.assertRaises(ValueError):
            self.store.create("task", {"note": "no title"})

    def test_unknown_entity(self):
        with self.assertRaises(KeyError):
            self.store.list("nope")

    def test_legal_transition_path(self):
        row = self.store.create("task", {"title": "A"})
        row = self.store.transition("task", row["id"], "start")
        self.assertEqual(row["status"], "doing")
        row = self.store.transition("task", row["id"], "finish")
        self.assertEqual(row["status"], "done")

    def test_illegal_transition_rejected_and_row_unchanged(self):
        row = self.store.create("task", {"title": "B"})
        with self.assertRaises(ValueError):
            self.store.transition("task", row["id"], "finish")  # new -> finish illegal
        self.assertEqual(self.store.get("task", row["id"])["status"], "new")

    def test_transition_records_history(self):
        row = self.store.create("task", {"title": "C"})
        self.store.transition("task", row["id"], "start")
        dash = self.store.dashboard()
        self.assertEqual(len(dash["recent"]), 1)
        self.assertEqual(dash["recent"][0]["from_status"], "new")
        self.assertEqual(dash["recent"][0]["to_status"], "doing")

    def test_outbox_queued_on_configured_transition_only(self):
        row = self.store.create("task", {"title": "D"})
        self.store.transition("task", row["id"], "start")  # no template
        self.assertEqual(self.store.outbox_list(), [])
        self.store.transition("task", row["id"], "finish")  # template "done"
        outbox = self.store.outbox_list()
        self.assertEqual(len(outbox), 1)
        self.assertIn("D", outbox[0]["message"])
        self.assertIn("Test Shop", outbox[0]["message"])
        self.assertEqual(outbox[0]["sent"], 0)

    def test_outbox_mark_sent(self):
        row = self.store.create("task", {"title": "E"})
        self.store.transition("task", row["id"], "start")
        self.store.transition("task", row["id"], "finish")
        msg = self.store.outbox_list()[0]
        done = self.store.outbox_mark_sent(msg["id"])
        self.assertEqual(done["sent"], 1)
        self.assertEqual(self.store.dashboard()["outbox_pending"], 0)

    def test_dashboard_counts(self):
        self.store.create("task", {"title": "F"})
        self.store.create("task", {"title": "G"})
        dash = self.store.dashboard()
        self.assertEqual(dash["counts"]["task"], {"new": 2})
        self.assertEqual(dash["outbox_pending"], 0)


if __name__ == "__main__":
    unittest.main()
