# Spec: bonestack-core — Design

## Architecture
One Python module, `bones.py`, with no imports beyond the standard library
(`http.server`, `sqlite3`, `json`, `urllib.parse`, `datetime`, `os`).

```
config.py  (app: entities, fields, workflow table, outbox templates, port)
    │
    ▼
bones.py   (Store: sqlite helpers │ Workflow: transition table │ Outbox
            │ Dashboard: aggregate queries │ Server: ThreadingHTTPServer)
    │
    ▼
static/index.html + bones.css  (vanilla JS fetch() against the JSON API)
```

## Data model (SQLite)
- One table per entity: `id INTEGER PRIMARY KEY`, one column per declared
  field (TEXT/INTEGER/REAL), plus `status TEXT`, `created_at TEXT`,
  `updated_at TEXT`.
- `history(id, entity, entity_id, from_status, to_status, at)` — append-only.
- `outbox(id, entity, entity_id, channel, message, sent INTEGER, created_at)`.

## API (JSON)
- `GET /api/<entity>` — list newest-first.
- `POST /api/<entity>` — create (body = field values; `status` defaults to
  the entity's initial status from config).
- `POST /api/<entity>/<id>/<action>` — workflow transition; `action` maps to
  a target status via the workflow table. Rejects unknown actions (404) and
  illegal transitions (409).
- `DELETE /api/<entity>/<id>` — delete row.
- `GET /api/outbox` — pending first, then sent.
- `POST /api/outbox/<id>/mark-sent` — mark as sent by the human.
- `GET /api/dashboard` — `{counts: {entity: {status: n}}, recent: [...],
  outbox_pending: n}`.
- `GET /` — serves `static/index.html`; `/static/*` serves CSS/JS.

## Workflow semantics
- Transitions are declared as `(from_status, action) -> to_status` plus an
  optional outbox template name. The engine looks the pair up; anything not
  in the table is illegal — there is no default-allow.
- A transition runs in one SQLite transaction: update row + insert history +
  insert outbox row (if a template is configured). Partial writes are
  impossible by construction.

## Error handling
- Unknown entity/action → 404 `{"error": "..."}`.
- Illegal transition → 409. Bad JSON / missing required field → 400.
- The server never crashes on a bad request; it logs and returns JSON.

## Testing strategy
`tests/test_bones.py` (unittest, temp SQLite file per test):
- CRUD round-trip for a sample entity.
- Full legal transition path and one illegal transition (expects 409 + no-op).
- Outbox: transition creates exactly one queued message with rendered fields.
- Dashboard counts match inserted rows.
