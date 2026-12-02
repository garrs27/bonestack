# BoneStack skeleton

The template every BoneStack app is born from. One file is the whole skeleton:

- **`bones.py`** — the core (v1.0.0): entity CRUD, closed workflow engine,
  notification outbox, dashboard shell. Python 3 stdlib only. Vendored
  **identical** into every app; app behaviour lives in the app's `config.py`.
- **`create_app.py`** — the generator: `python3 skeleton/create_app.py
  --name <app> --port <port>` scaffolds `apps/<app>/` from this skeleton.
- **`static/bones.css`** — the shared design system every app wears.
- **`spec-template.md`** — the spec shape a new app starts from.

## The four bones

1. **CRUD** — entities declared in `config.py` become SQLite tables + a JSON API.
2. **Workflow** — a closed transition table. A transition not in the table is
   rejected (HTTP 409). Every move is recorded in `history`.
3. **Outbox** — transitions can queue a rendered message (WhatsApp-ready text).
   The app never sends anything; a human copies the text.
4. **Dashboard** — counts per status, recent history, pending outbox.

## Make a new app

1. Write the spec first: `.kiro/specs/<app>/requirements.md`, `design.md`,
   `tasks.md` (copy `spec-template.md`).
2. `python3 skeleton/create_app.py --name <app> --port 8001`
3. Fill in `apps/<app>/config.py` from the spec.
4. Add `seed.py` + `static/index.html`, write tests in `tests/`.
5. `cd apps/<app> && python3 server.py` — the app is live.
