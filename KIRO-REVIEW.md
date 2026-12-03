# BoneStack — Spec Review: `skeleton/bones.py` vs `.kiro/specs/bonestack-core/`

**Reviewed:** 2026-12-03  
**Reviewer:** Kiro  
**Files reviewed:**
- `skeleton/bones.py` (skeleton core)
- `skeleton/create_app.py` (generator)
- `tests/test_bones.py` (test suite)
- `.kiro/specs/bonestack-core/requirements.md`, `design.md`, `tasks.md`
- `apps/antrianku/config.py`, `apps/stokku/config.py` (for real-world usage context)

---

## Verdict Table

| Req ID | Title | Verdict | Notes |
|--------|-------|---------|-------|
| REQ-CORE-1 | Generic entity CRUD | **PASS** | All acceptance criteria met. One design-level omission noted (see §1). |
| REQ-CORE-2 | Closed workflow engine | **PASS ⚠** | Core behaviour correct. One status-code deviation from design spec (see §2). |
| REQ-CORE-3 | Notification outbox | **PASS** | All acceptance criteria met; outbox never sends. |
| REQ-CORE-4 | Dashboard shell | **PASS** | Counts, recent-20, outbox_pending all present. |
| REQ-CORE-5 | Zero dependencies, one command | **PASS** | stdlib only; `python3 server.py` pattern implemented. |
| REQ-CORE-6 | App generator | **GAP** | CLI interface and output differ from spec acceptance criteria (see §6). |

---

## §1 — REQ-CORE-1: Generic Entity CRUD

**Verdict: PASS**

### What the spec requires
- `POST /api/<entity>` creates a row and returns it with an integer `id`.
- `GET /api/<entity>` lists rows newest-first.
- Unknown entity names return HTTP 404.

### Code evidence

| Behaviour | Location |
|-----------|----------|
| `create()` inserts and returns `dict(row)` with `id` | `bones.py:68–101` |
| `list()` queries `ORDER BY id DESC` | `bones.py:110–114` |
| `delete()` exposed as `DELETE /api/<entity>/<id>` | `bones.py:116–121` |
| `KeyError` on unknown entity dispatched as HTTP 404 | `bones.py:342` |
| Required-field validation raises `ValueError` → HTTP 400 | `bones.py:77` |
| Schema init creates one table per entity with `AUTOINCREMENT` integer PK | `bones.py:48–59` |

All three acceptance criteria are satisfied.

### Minor: single-row GET not routed

`design.md` mentions `GET /api/<entity>` for list and implicitly a single-row
read. `Store.get()` (line 103) exists and is used internally, but no HTTP route
for `GET /api/<entity>/<id>` is wired in `BoneHandler._route()`. The
requirements acceptance criteria do not call it out, so this is a **design gap,
not a requirements gap**. The existing front-ends are fine because they retrieve
rows from the list endpoint.

---

## §2 — REQ-CORE-2: Closed Workflow Engine

**Verdict: PASS ⚠ (one status-code deviation)**

### What the spec requires
- A listed transition succeeds and updates `status` + `updated_at`.
- An unlisted transition is rejected with HTTP 409; the row is unchanged.
- Every transition is recorded in the `history` table.
- Design spec additionally says: "Rejects unknown actions (404) and illegal
  transitions (409)." (`design.md:30`)

### Code evidence

| Behaviour | Location |
|-----------|----------|
| Closed-table lookup: iterate `WORKFLOW[entity]` for `(current, action)` match | `bones.py:173–179` |
| No match raises `ValueError("illegal transition: ...")` | `bones.py:180–185` |
| Status update + history insert in one `conn` transaction (no `conn.commit()` until after all three writes) | `bones.py:186–203` |
| `ValueError` whose message starts with `"illegal transition"` → HTTP 409 | `bones.py:347–348` |
| Row is unchanged on illegal transition: test `test_illegal_transition_rejected_and_row_unchanged` | `tests/test_bones.py:68–72` |

### Deviation: unknown action returns 409 instead of 404

`design.md` distinguishes two failure cases:

> Rejects **unknown actions** (404) and **illegal transitions** (409).

The code does not distinguish them. `transition()` does a single scan for
`(current_status, action)` in the table. If no row is found — whether because
the action string has never been declared anywhere in the table, or because the
action is valid but not permitted from the current status — the same
`ValueError("illegal transition: ...")` is raised and dispatched as HTTP 409.

**Concrete example:** a client calls `POST /api/task/1/teleport` on the test
config. The action `"teleport"` does not exist in any transition. The code
returns HTTP 409 (`"illegal transition: task #1 is 'new', cannot 'teleport'
(allowed here: ['drop', 'start'])"`) rather than HTTP 404.

This is a minor deviation. The semantic information is present in the error
message body; only the status code is wrong relative to the design spec. The
requirements acceptance criteria (`requirements.md:20–24`) do not explicitly
require a 404/409 split — they only require that "a transition NOT in the table
is rejected with HTTP 409", which is satisfied. The deviation only matters if a
client needs to distinguish "typo in URL" from "wrong time to perform this
action".

---

## §3 — REQ-CORE-3: Notification Outbox

**Verdict: PASS**

### What the spec requires
- A configured transition creates exactly one outbox row with rendered text.
- `GET /api/outbox` lists pending first.
- `mark-sent` flips `sent=1`; never deletes the row.
- The app never sends anything itself.

### Code evidence

| Behaviour | Location |
|-----------|----------|
| Outbox insert fires only when `template_name` is truthy (i.e. the transition has a configured template) | `bones.py:193–203` |
| Template rendered via `str.format()` with keys from `_fmt_keys()` and missing keys filled with `""` | `bones.py:197–200` |
| `template_context` hook lets config inject extra keys (e.g. StokKu's computed `qty`) | `bones.py:195–196` |
| `outbox_list()` queries `ORDER BY sent ASC, id DESC` — pending (sent=0) rows first | `bones.py:206–209` |
| `outbox_mark_sent()` executes `UPDATE outbox SET sent = 1 WHERE id = ?`; row is never deleted | `bones.py:211–219` |
| No outbox row for transitions without a template name (`None`) | `bones.py:193` and confirmed by `test_outbox_queued_on_configured_transition_only` |
| No network call, no SMTP, no HTTP client — only SQLite writes | confirmed by `import` audit (see §5) |

The test at `tests/test_bones.py:76–91` additionally verifies the rendered
message contains the entity field value and the shop name, confirming template
interpolation is live data not a static string.

---

## §4 — REQ-CORE-4: Dashboard Shell

**Verdict: PASS**

### What the spec requires
- `GET /api/dashboard` returns `counts` (per status per entity), `recent` history
  (latest 20), and `outbox_pending` count.
- The served HTML page renders all three without JavaScript errors.

### Code evidence

| Behaviour | Location |
|-----------|----------|
| `counts` built by `GROUP BY status` for each entity in config | `bones.py:224–226` |
| `recent` = last 20 history rows via `ORDER BY id DESC LIMIT 20` | `bones.py:227–229` |
| `outbox_pending` = `COUNT(*) WHERE sent = 0` | `bones.py:230–231` |
| `extra_dashboard` hook lets apps add domain-specific keys without touching bones | `bones.py:232–234` |
| Dashboard counts verified in `test_dashboard_counts` | `tests/test_bones.py:107–111` |

The `static/index.html` files in the two apps (`apps/antrianku/static/index.html`,
`apps/stokku/static/index.html`) are hand-crafted and not part of `bones.py`
itself. The requirement for "HTML page renders all three without JavaScript
errors" depends on those app-level files; the skeleton core fulfils its half
(the API data) correctly.

---

## §5 — REQ-CORE-5: Zero Dependencies, One Command

**Verdict: PASS**

### What the spec requires
- Python 3.10+ stdlib only; no `pip install`.
- `python3 server.py` starts the server.

### Code evidence

All top-level imports in `bones.py` (lines 17–23):

```
import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
```

One deferred import at line 246 (`import string` inside `_fmt_keys()`). All
are stdlib modules present in every CPython 3.10+ distribution.

The `serve()` function (line 358) starts a `ThreadingHTTPServer` and blocks
on `server.serve_forever()`. The two app `server.py` files call it as:

```python
bones.serve(config.CONFIG, db_file=config.DB_FILE, static_dir="static")
```

This matches the "one command" pattern. No environment setup, no virtual env,
no package installation required.

---

## §6 — REQ-CORE-6: App Generator

**Verdict: GAP**

### What the spec requires (requirements.md:46–49)

> `python3 skeleton/create_app.py --spec .kiro/specs/<app>` creates `apps/<app>/`
> with vendored `bones.py`, `config.py`, `server.py`, `static/` and **a seed
> script**; the generated app passes its smoke test.

### Deviations found

**Gap 1 — Wrong CLI interface**

The generator accepts `--name <app> --port <port>`, not `--spec .kiro/specs/<app>`:

```python
# create_app.py:91–92
ap.add_argument("--name", required=True, ...)
ap.add_argument("--port", required=True, type=int, ...)
```

The spec acceptance requires `--spec` pointing at the spec directory. This
means the generator cannot read the spec files to auto-populate the config stub
with entities, workflow, and templates, which is the core value proposition of
the `--spec` interface. The README correctly documents the actual `--name`
interface (README.md:50), which means the README and the spec are out of sync.

**Gap 2 — Generator does not produce `seed.py`**

The spec requires a seed script in the output. The generator creates:
- `apps/<name>/bones.py` ✓
- `apps/<name>/static/bones.css` ✓
- `apps/<name>/server.py` ✓
- `apps/<name>/config.py` (stub) ✓
- `apps/<name>/static/index.html` ✗ **missing**
- `apps/<name>/seed.py` ✗ **missing**

The existing apps (`antrianku/`, `stokku/`) have both `seed.py` and
`static/index.html`, but those were hand-written, not generated. A newly
scaffolded app produced by the current generator would fail immediately: running
`python3 server.py` would serve the app but hitting `/` would return a 404
because there is no `static/index.html`.

**Gap 3 — Smoke test not defined**

The spec says "the generated app passes its smoke test". There is no smoke test
in `tests/` for a generated app, and the generator does not emit one.

### What is not a gap

The core behaviour the generator does implement is correct: `bones.py` is
copied verbatim (not modified), the server wiring in `server.py` is correct,
and the config stub explicitly directs the developer to fill it from the Kiro
spec — consistent with the spec-first principle.

---

## Cross-cutting: Atomicity and the "No Default-Allow" Rule

Both the closed-table rule and the outbox-no-send rule warrant a broader pass:

**Atomicity** (`design.md` — "Partial writes are impossible by construction"):  
`transition()` opens one SQLite connection context, writes the status update,
the history row, and the outbox row (when applicable) before the single
`conn.commit()` at line 204. A Python exception before `commit()` rolls the
transaction back. This is correct; partial writes are not possible.

**No invented transitions:**  
The workflow table is never consulted for read-only "what could happen" logic.
The only code path that touches `WORKFLOW[entity]` is `transition()` (line
163), and it only consults the table to approve a specific `(from, action)` pair
the caller requested. There is no code that iterates the table to generate
possible next actions or suggests them. The skeleton cannot invent a transition.

**Outbox never sends:**  
No network socket is opened anywhere in `bones.py`. The only I/O primitives
used are `sqlite3` (file) and `http.server` (inbound TCP only). The outbox
path in `transition()` exclusively writes to the `outbox` SQLite table. The
`mark-sent` endpoint only sets `sent = 1`.

---

## Summary

| Area | Status |
|------|--------|
| Entity CRUD (`bones.py`) | Correct; GET single-row not routed (design gap, not req gap) |
| Closed workflow enforcement | Correct; unknown-action returns 409 instead of spec's 404 |
| Transition atomicity | Correct; single transaction, no partial writes |
| Outbox rendering and no-send | Correct; template interpolation, SQLite-only, never deletes |
| Dashboard aggregates | Correct; counts + recent-20 + pending count |
| Stdlib-only imports | Correct |
| Generator CLI | Wrong flag (`--name` not `--spec`) |
| Generator output completeness | Missing `seed.py` and `static/index.html` |
| Test coverage | Covers CRUD, transitions, outbox, dashboard; no generator smoke test |

---

## Resolution addendum (added by the operator, 2026-12-03 — Kiro's review above is unedited)

The retry pass that produced this review also closed its findings, the same day:

- **REQ-CORE-6 (was GAP)** — `skeleton/create_app.py` now accepts
  `--spec .kiro/specs/<app>` exactly as the requirements demand (app name from
  the spec folder; port from `--port`, else from the spec's design/requirements,
  else 8010; the old `--name/--port` mode still works). It also scaffolds
  `seed.py` (one sample row per declared entity) and `static/index.html`
  (a generic dashboard shell driven entirely by the bone API). To make that
  shell possible, `dashboard()` now also exposes the workflow table.
  `tests/test_generator.py` scaffolds an app from a spec in a temp tree,
  fills its config, seeds it, boots it and drives it over real HTTP —
  including the full legal path, a 409 and a 404.
- **REQ-CORE-2 deviation (was PASS-with-warning)** — unknown actions now return
  HTTP 404 as `design.md` specifies (`Store.transition` raises `KeyError` for
  actions absent from the table; known-but-illegal transitions still return
  409 with the row unchanged).
- **REQ-CORE-1 note** — `GET /api/<entity>/<id>` remains unrouted by design;
  the requirements' acceptance criteria do not require it.

`bones.py` was re-vendored byte-identical into both apps after the fix
(`diff` verified). Full suite after the fixes: **25/25 tests pass**, and both
real apps were smoke-run again (dashboard 200, unknown action 404, illegal
transition 409).
