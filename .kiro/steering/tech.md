# BoneStack — Tech Steering

## Stack (locked)
- **Language:** Python 3.10+ standard library only. No third-party packages.
- **HTTP:** `http.server.ThreadingHTTPServer` + a tiny router written by hand.
- **Storage:** `sqlite3`, one file per app (`data.db` next to `server.py`).
- **Frontend:** vanilla HTML + CSS + JS, no framework, no build step. One
  `index.html` per app, one shared `bones.css` design system.
- **Tests:** `unittest` (stdlib). Run with `python3 -m unittest discover -s tests -v`.

## Rules
1. **No dependency may be added** without updating this file and the README.
   Default answer to "can I add X?" is no.
2. **Every bone ships with a test.** CRUD, workflow transitions, outbox
   ordering — if it is not tested, it is not done.
3. **JSON API only between frontend and backend.** Endpoints:
   `GET /api/<entity>`, `POST /api/<entity>`, `POST /api/<entity>/<id>/<action>`,
   `GET /api/outbox`, `POST /api/outbox/<id>/mark-sent`, `GET /api/dashboard`.
   All responses are JSON; all errors are `{"error": "..."}` with an HTTP status.
4. **Workflow transitions are a closed table.** A transition not listed in the
   app spec is rejected with HTTP 409. Never invent a transition in code.
5. **IDs are integers** (SQLite autoincrement). Timestamps are ISO-8601 UTC.
6. **The outbox never sends.** It queues rendered message text; a human copies
   it to WhatsApp. `mark-sent` only records that the human did so.
7. **Ports:** AntrianKu `8001`, StokKu `8002` (skeleton template uses `8000`).
8. **Code style:** short functions, explicit names, comments only where the
   *why* is not obvious. No cleverness.
