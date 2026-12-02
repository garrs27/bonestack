# Spec: bonestack-core — Requirements

## Introduction
The skeleton core (`bones.py`) is the shared foundation every BoneStack app is
built from. It provides four bones: entity CRUD, a status workflow engine, a
notification outbox, and a one-page dashboard shell. The core knows nothing
about queues or stock — all app behaviour comes from a small `config.py`.

## Requirements

### REQ-CORE-1: Generic entity CRUD
The core SHALL store arbitrary entities (defined in `config.py`) in SQLite and
expose create / read / update / delete over a JSON API.
- **Acceptance:** `POST /api/<entity>` with valid fields creates a row and
  returns it with an integer `id`; `GET /api/<entity>` lists rows newest-first;
  unknown entity names return HTTP 404.

### REQ-CORE-2: Closed workflow engine
The core SHALL enforce status transitions from a closed table in `config.py`.
- **Acceptance:** a transition listed in the table succeeds and updates
  `status` + `updated_at`; a transition NOT in the table is rejected with
  HTTP 409 and the row is unchanged; every transition is recorded in a
  `history` table (entity, id, from, to, at).

### REQ-CORE-3: Notification outbox
The core SHALL queue rendered message texts (from templates in `config.py`)
when a workflow transition fires, and expose them via the API.
- **Acceptance:** a configured transition creates exactly one outbox row with
  the rendered text; `GET /api/outbox` lists pending first; `mark-sent`
  flips `sent=1` and never deletes the row.

### REQ-CORE-4: Dashboard shell
The core SHALL serve a one-page dashboard: counts per status for each entity,
recent history, and the pending outbox.
- **Acceptance:** `GET /api/dashboard` returns counts, recent history (latest
  20), and pending outbox count; the served HTML page renders all three
  without JavaScript errors.

### REQ-CORE-5: Zero dependencies, one command
The core SHALL run on Python 3.10+ stdlib only and start with `python3 server.py`.
- **Acceptance:** fresh checkout, no `pip install`, `python3 server.py` serves
  on the configured port; `python3 -m unittest discover -s tests` passes.

### REQ-CORE-6: App generator
A generator script SHALL scaffold a new app from the skeleton + an app spec.
- **Acceptance:** `python3 skeleton/create_app.py --spec .kiro/specs/<app>`
  creates `apps/<app>/` with vendored `bones.py`, `config.py`, `server.py`,
  `static/` and a seed script; the generated app passes its smoke test.
