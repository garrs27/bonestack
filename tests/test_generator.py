"""Generator tests (REQ-CORE-6): create_app.py --spec scaffolds a complete
app folder (bones, config, server, seed, static incl. index.html) and the
generated app passes an end-to-end smoke test over real HTTP."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8123

SPEC_FILES = {
    "requirements.md": "# Spec: testapp — Requirements\n\nA throwaway app "
                       "used by the generator smoke test.\n",
    "design.md": "# Spec: testapp — Design\n\nRuns on localhost port "
                 f"{PORT}. One entity, a closed workflow.\n",
    "tasks.md": "# Spec: testapp — Tasks\n\n- [x] smoke\n",
}

REAL_CONFIG = '''"""Testapp — filled-in config (stands in for a human/agent
filling the generated stub from the spec)."""

APP_NAME = "Testapp"
SHOP_NAME = "Toko Uji"
PORT = %d
DB_FILE = "data.db"

ENTITIES = {
    "thing": {
        "fields": {"name": ("TEXT", True)},
        "initial_status": "new",
    },
}

WORKFLOW = {
    "thing": {
        ("new", "start"): ("doing", None),
        ("doing", "finish"): ("done", "done"),
    },
}

OUTBOX_TEMPLATES = {"done": "Halo {name}, barangmu sudah selesai."}

CONFIG = {
    "APP_NAME": APP_NAME, "SHOP_NAME": SHOP_NAME, "PORT": PORT,
    "DB_FILE": DB_FILE, "ENTITIES": ENTITIES, "WORKFLOW": WORKFLOW,
    "OUTBOX_TEMPLATES": OUTBOX_TEMPLATES,
}
''' % PORT


def http(method, path, body=None):
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode()
        try:
            return exc.code, json.loads(raw) if raw else {}
        except ValueError:
            return exc.code, {"raw": raw}


class GeneratorSmokeTest(unittest.TestCase):
    """Scaffold in a temp copy of the repo layout, fill the config stub
    the way the spec workflow prescribes, then drive the app over HTTP."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="bonestack-gen-")
        shutil.copytree(os.path.join(REPO, "skeleton"),
                        os.path.join(cls.tmp, "skeleton"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        spec_dir = os.path.join(cls.tmp, ".kiro", "specs", "testapp")
        os.makedirs(spec_dir)
        for fname, text in SPEC_FILES.items():
            with open(os.path.join(spec_dir, fname), "w") as fh:
                fh.write(text)
        gen = subprocess.run(
            [sys.executable, "skeleton/create_app.py", "--spec",
             ".kiro/specs/testapp"],
            cwd=cls.tmp, capture_output=True, text=True)
        assert gen.returncode == 0, gen.stdout + gen.stderr
        cls.app = os.path.join(cls.tmp, "apps", "testapp")
        # Fill the stub from the "spec" — the documented human/agent step.
        with open(os.path.join(cls.app, "config.py"), "w") as fh:
            fh.write(REAL_CONFIG)
        seed = subprocess.run([sys.executable, "seed.py"], cwd=cls.app,
                              capture_output=True, text=True)
        assert seed.returncode == 0, seed.stdout + seed.stderr
        cls.server = subprocess.Popen(
            [sys.executable, "server.py"], cwd=cls.app,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                status, _ = http("GET", "/api/dashboard")
                if status == 200:
                    break
            except Exception:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("generated app server never came up")

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_scaffold_files_complete(self):
        for rel in ("bones.py", "config.py", "server.py", "seed.py",
                    os.path.join("static", "bones.css"),
                    os.path.join("static", "index.html")):
            self.assertTrue(os.path.isfile(os.path.join(self.app, rel)), rel)
        with open(os.path.join(REPO, "skeleton", "bones.py"), "rb") as a, \
                open(os.path.join(self.app, "bones.py"), "rb") as b:
            self.assertEqual(a.read(), b.read(), "vendored bones.py must be identical")

    def test_port_came_from_spec(self):
        with open(os.path.join(self.app, "config.py")) as fh:
            stub = fh.read()
        self.assertIn(f"PORT = {PORT}", stub)

    def test_generated_app_smoke(self):
        # Dashboard shell is served and the API is alive.
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}/")
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("Testapp", resp.read().decode())
        status, dash = http("GET", "/api/dashboard")
        self.assertEqual(status, 200)
        self.assertEqual(dash["counts"]["thing"], {"new": 1})  # the seed row
        self.assertIn(["new", "start", "doing"], dash["workflow"]["thing"])
        # Full legal path + outbox.
        status, row = http("POST", "/api/thing", {"name": "Barang Uji"})
        self.assertEqual(status, 201)
        tid = row["id"]
        status, row = http("POST", f"/api/thing/{tid}/start")
        self.assertEqual((status, row["status"]), (200, "doing"))
        status, row = http("POST", f"/api/thing/{tid}/finish")
        self.assertEqual((status, row["status"]), (200, "done"))
        status, outbox = http("GET", "/api/outbox")
        self.assertTrue(any("Barang Uji" in m["message"] for m in outbox))
        # Closed table: known action from the wrong status -> 409, no-op.
        status, _ = http("POST", f"/api/thing/{tid}/start")
        self.assertEqual(status, 409)
        status, row = http("GET", "/api/thing")
        self.assertEqual([r for r in row if r["id"] == tid][0]["status"], "done")
        # Unknown action -> 404 (design.md error contract).
        status, _ = http("POST", f"/api/thing/{tid}/explode")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
