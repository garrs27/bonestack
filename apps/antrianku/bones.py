"""BoneStack skeleton core v1.0.0.

The shared foundation every BoneStack app is built from. Four bones, nothing else:

1. Entity CRUD (SQLite, one table per entity, configured in config.py)
2. A closed status-workflow engine (illegal transitions are rejected, never invented)
3. A notification outbox (queued message text; the app never sends anything itself)
4. A one-page dashboard shell (counts, recent history, pending outbox)

Standard library only. No third-party imports. This file is vendored IDENTICAL
into every app (see .kiro/steering/structure.md); app behaviour lives in the
app's config.py, never in edits to this file.

Written to the spec in .kiro/specs/bonestack-core/ (requirements/design/tasks).
"""

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

VERSION = "1.0.0"


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    """SQLite store for one app. One connection per operation + a write lock:
    simple, correct, and fast enough for a single-operator shop app."""

    def __init__(self, db_path, config):
        self.db_path = db_path
        self.config = config
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self):
        with self._lock, self._connect() as conn:
            for name, spec in self.config["ENTITIES"].items():
                cols = ["id INTEGER PRIMARY KEY AUTOINCREMENT"]
                for field, (ftype, _req) in spec["fields"].items():
                    cols.append(f"{field} {ftype}")
                cols += ["status TEXT NOT NULL", "created_at TEXT NOT NULL",
                         "updated_at TEXT NOT NULL"]
                conn.execute(f"CREATE TABLE IF NOT EXISTS {name} ({', '.join(cols)})")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS history ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, entity TEXT NOT NULL, "
                "entity_id INTEGER NOT NULL, from_status TEXT, to_status TEXT, "
                "at TEXT NOT NULL)")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS outbox ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, entity TEXT NOT NULL, "
                "entity_id INTEGER NOT NULL, channel TEXT NOT NULL DEFAULT 'whatsapp', "
                "message TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0, "
                "created_at TEXT NOT NULL)")
            conn.commit()

    # -- CRUD -------------------------------------------------------------
    def create(self, entity, fields):
        spec = self.config["ENTITIES"].get(entity)
        if spec is None:
            raise KeyError(entity)
        fields = dict(fields)
        for fname, (_ftype, required) in spec["fields"].items():
            if required and not fields.get(fname):
                raise ValueError(f"missing required field: {fname}")
        # App hook: derive initial status / assign values before insert.
        derive = self.config.get("derive_status")
        status = derive(entity, fields) if derive else spec["initial_status"]
        before = self.config.get("before_create")
        if before:
            fields = before(entity, fields, self)
        ts = now_iso()
        cols = list(spec["fields"].keys()) + ["status", "created_at", "updated_at"]
        vals = [fields.get(c) for c in spec["fields"].keys()] + [status, ts, ts]
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                f"INSERT INTO {entity} ({', '.join(cols)}) "
                f"VALUES ({', '.join('?' * len(cols))})", vals)
            conn.commit()
            row = self._get(conn, entity, cur.lastrowid)
        return dict(row)

    def _get(self, conn, entity, row_id):
        row = conn.execute(
            f"SELECT * FROM {entity} WHERE id = ?", (row_id,)).fetchone()
        if row is None:
            raise LookupError(f"{entity} #{row_id} not found")
        return row

    def get(self, entity, row_id):
        if entity not in self.config["ENTITIES"]:
            raise KeyError(entity)
        with self._connect() as conn:
            return dict(self._get(conn, entity, row_id))

    def list(self, entity):
        if entity not in self.config["ENTITIES"]:
            raise KeyError(entity)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM {entity} ORDER BY id DESC").fetchall()
        return [dict(r) for r in rows]

    def delete(self, entity, row_id):
        if entity not in self.config["ENTITIES"]:
            raise KeyError(entity)
        with self._lock, self._connect() as conn:
            self._get(conn, entity, row_id)
            conn.execute(f"DELETE FROM {entity} WHERE id = ?", (row_id,))
            conn.commit()
        return True

    def update_fields(self, entity, row_id, fields):
        """Update arbitrary fields of a row (for app-specific endpoints such
        as StokKu set-stock). Status is NOT touched here — callers re-derive
        it explicitly via set_status() when the app's spec says so."""
        if entity not in self.config["ENTITIES"]:
            raise KeyError(entity)
        allowed = set(self.config["ENTITIES"][entity]["fields"])
        fields = {k: v for k, v in fields.items() if k in allowed}
        if not fields:
            raise ValueError("no updatable fields")
        fields["updated_at"] = now_iso()
        assignments = ", ".join(f"{k} = ?" for k in fields)
        with self._lock, self._connect() as conn:
            self._get(conn, entity, row_id)
            conn.execute(f"UPDATE {entity} SET {assignments} WHERE id = ?",
                         (*fields.values(), row_id))
            conn.commit()
            return dict(self._get(conn, entity, row_id))

    def set_status(self, entity, row_id, to_status):
        """Direct status change WITH a history record. Only for statuses that
        are DERIVED from data (e.g. StokKu low/ok from stock level). Real
        workflow moves must still go through transition()."""
        with self._lock, self._connect() as conn:
            row = dict(self._get(conn, entity, row_id))
            if row["status"] == to_status:
                return row
            ts = now_iso()
            conn.execute(
                f"UPDATE {entity} SET status = ?, updated_at = ? WHERE id = ?",
                (to_status, ts, row_id))
            conn.execute(
                "INSERT INTO history (entity, entity_id, from_status, to_status, at) "
                "VALUES (?, ?, ?, ?, ?)",
                (entity, row_id, row["status"], to_status, ts))
            conn.commit()
            return dict(self._get(conn, entity, row_id))

    # -- Workflow ---------------------------------------------------------
    def transition(self, entity, row_id, action):
        """Move a row along its workflow. Returns the updated row.

        Raises LookupError (no such row), KeyError (unknown entity/action),
        ValueError (transition not in the closed table -> HTTP 409).
        Everything happens in ONE transaction: status update + history row +
        outbox row (when the transition has a template)."""
        if entity not in self.config["ENTITIES"]:
            raise KeyError(entity)
        table = self.config.get("WORKFLOW", {}).get(entity, {})
        if action not in {act for (_frm, act) in table}:
            raise KeyError(action)  # unknown action -> HTTP 404 (design.md)
        with self._lock, self._connect() as conn:
            row = dict(self._get(conn, entity, row_id))
            current = row["status"]
            step = None
            for (frm, act), dest in table.items():
                if frm == current and act == action:
                    step = dest
                    break
            if step is None:
                known = sorted({a for (_f, a) in table if _f == current})
                raise ValueError(
                    f"illegal transition: {entity} #{row_id} is '{current}', "
                    f"cannot '{action}' (allowed here: {known or 'none'})")
            to_status, template_name = step
            ts = now_iso()
            conn.execute(
                f"UPDATE {entity} SET status = ?, updated_at = ? WHERE id = ?",
                (to_status, ts, row_id))
            conn.execute(
                "INSERT INTO history (entity, entity_id, from_status, to_status, at) "
                "VALUES (?, ?, ?, ?, ?)", (entity, row_id, current, to_status, ts))
            if template_name:
                template = self.config.get("OUTBOX_TEMPLATES", {}).get(template_name, "")
                ctx = dict(row)
                ctx["status"] = to_status
                ctx["shop"] = self.config.get("SHOP_NAME", "")
                extra = self.config.get("template_context")
                if extra:
                    ctx.update(extra(entity, dict(row), to_status) or {})
                message = template.format(**{k: ctx.get(k, "") for k in _fmt_keys(template)})
                conn.execute(
                    "INSERT INTO outbox (entity, entity_id, message, created_at) "
                    "VALUES (?, ?, ?, ?)", (entity, row_id, message, ts))
            conn.commit()
            return dict(self._get(conn, entity, row_id))

    # -- Outbox -----------------------------------------------------------
    def outbox_list(self):
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM outbox ORDER BY sent ASC, id DESC").fetchall()
        return [dict(r) for r in rows]

    def outbox_mark_sent(self, msg_id):
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM outbox WHERE id = ?", (msg_id,)).fetchone()
            if row is None:
                raise LookupError(f"outbox #{msg_id} not found")
            conn.execute("UPDATE outbox SET sent = 1 WHERE id = ?", (msg_id,))
            conn.commit()
            return dict(conn.execute(
                "SELECT * FROM outbox WHERE id = ?", (msg_id,)).fetchone())

    # -- Dashboard --------------------------------------------------------
    def dashboard(self):
        data = {"counts": {}, "recent": [], "outbox_pending": 0,
                "workflow": {
                    entity: sorted([frm, act, dest[0]]
                                   for (frm, act), dest in table.items())
                    for entity, table in self.config.get("WORKFLOW", {}).items()}}
        with self._connect() as conn:
            for entity in self.config["ENTITIES"]:
                rows = conn.execute(
                    f"SELECT status, COUNT(*) c FROM {entity} GROUP BY status").fetchall()
                data["counts"][entity] = {r["status"]: r["c"] for r in rows}
            data["recent"] = [dict(r) for r in conn.execute(
                "SELECT * FROM history ORDER BY id DESC LIMIT 20").fetchall()]
            data["outbox_pending"] = conn.execute(
                "SELECT COUNT(*) c FROM outbox WHERE sent = 0").fetchone()["c"]
        extra = self.config.get("extra_dashboard")
        if extra:
            data.update(extra(self) or {})
        return data


def _fmt_keys(template):
    """Field names used in a str.format template, so missing keys render as ''."""
    import string
    return [fname for _, fname, _, _ in string.Formatter().parse(template) if fname]


# -- HTTP layer -----------------------------------------------------------

class BoneHandler(BaseHTTPRequestHandler):
    """JSON API + static files. Subclass and override handle_extra() to add
    app-specific routes (e.g. StokKu set-stock) before the bone routes run."""
    config = None
    store = None
    static_dir = "static"
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # keep stdout clean
        pass

    # -- helpers ----------------------------------------------------------
    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ValueError("invalid JSON body")

    def _serve_static(self, path):
        if path == "/":
            path = "/index.html"
        rel = path.lstrip("/")
        if rel.startswith("..") or rel.startswith("/"):
            return self._send_json(404, {"error": "not found"})
        full = os.path.join(self.static_dir, rel)
        if not os.path.isfile(full):
            return self._send_json(404, {"error": "not found"})
        ctype = {"html": "text/html; charset=utf-8",
                 "css": "text/css; charset=utf-8",
                 "js": "text/javascript; charset=utf-8"}.get(
                     os.path.splitext(full)[1].lstrip("."), "application/octet-stream")
        with open(full, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    # -- routing ----------------------------------------------------------
    def handle_extra(self, method, parts, body):
        """App-specific routes. Return (status, payload) or None to fall through."""
        return None

    def _route(self, method, path, body):
        parts = [p for p in urlparse(path).path.split("/") if p]
        extra = self.handle_extra(method, parts, body)
        if extra is not None:
            return extra
        if method == "GET" and not parts:
            return self._serve_static("/") or (200, None)
        if method == "GET" and parts[0] == "static":
            return self._serve_static("/" + "/".join(parts[1:])) or (200, None)
        if method == "GET" and parts == ["api", "dashboard"]:
            return 200, self.store.dashboard()
        if method == "GET" and parts == ["api", "outbox"]:
            return 200, self.store.outbox_list()
        if method == "POST" and len(parts) == 4 and parts[:2] == ["api", "outbox"] \
                and parts[3] == "mark-sent":
            return 200, self.store.outbox_mark_sent(int(parts[2]))
        if len(parts) >= 2 and parts[0] == "api":
            entity = parts[1]
            if method == "GET" and len(parts) == 2:
                return 200, self.store.list(entity)
            if method == "POST" and len(parts) == 2:
                return 201, self.store.create(entity, body)
            if method == "POST" and len(parts) == 4:
                # POST /api/<entity>/<id>/<action>
                return 200, self.store.transition(entity, int(parts[2]), parts[3])
            if method == "DELETE" and len(parts) == 3:
                self.store.delete(entity, int(parts[2]))
                return 200, {"deleted": int(parts[2])}
        return 404, {"error": "not found"}

    def _dispatch(self, method):
        try:
            body = self._read_json() if method in ("POST", "PUT", "PATCH") else {}
            status, payload = self._route(method, self.path, body)
            if payload is not None:
                self._send_json(status, payload)
        except KeyError as exc:
            self._send_json(404, {"error": f"unknown entity or action: {exc.args[0]}"})
        except LookupError as exc:
            self._send_json(404, {"error": str(exc)})
        except ValueError as exc:
            msg = str(exc)
            self._send_json(409 if msg.startswith("illegal transition") else 400,
                            {"error": msg})
        except Exception as exc:  # never crash the server on a bad request
            self._send_json(500, {"error": f"internal error: {exc}"})

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_DELETE(self):
        self._dispatch("DELETE")


def serve(config, db_file=None, static_dir="static"):
    """Start the app server. Blocks forever (until Ctrl-C)."""
    store = Store(db_file or config.get("DB_FILE", "data.db"), config)
    handler = type("AppHandler", (BoneHandler,), {
        "config": config, "store": store, "static_dir": static_dir})
    # Allow app-specific routes via a config-provided handler subclass hook.
    extra_handler = config.get("handler_class")
    if extra_handler is not None:
        handler = type("AppHandler", (extra_handler,), {
            "config": config, "store": store, "static_dir": static_dir})
    server = ThreadingHTTPServer(("127.0.0.1", config["PORT"]), handler)
    print(f"BoneStack v{VERSION} — {config['APP_NAME']} on "
          f"http://127.0.0.1:{config['PORT']} (Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
