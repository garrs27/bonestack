# 🦴 BoneStack

**A spec-first skeleton for micro-business apps — Kiroween 2026, Skeleton Crew category.**

Clone the bones, edit one Kiro spec, and the app regrows its flesh. Proven by two
completely different apps built from the same skeleton:

| App | What it is | Run it |
| --- | --- | --- |
| **AntrianKu** | Queue & appointment board for a barbershop / small clinic | `cd apps/antrianku && python3 server.py` → http://127.0.0.1:8001 |
| **StokKu** | Warung / small-shop inventory with low-stock alerts | `cd apps/stokku && python3 server.py` → http://127.0.0.1:8002 |

## Why this exists

Indonesian micro-businesses — warung owners, barbershops, small clinics — run on
one cheap phone or an old laptop, often on flaky mobile data. They need software
that starts with one command, needs no account, no cloud, no monthly bill, and
speaks their workflow. BoneStack is that: **zero dependencies, zero build step,
one command to run, data in a local SQLite file the owner owns.**

## The four bones

Every BoneStack app is the same four bones. What changes is the spec, not the
skeleton:

1. **Entity CRUD** — entities declared in `config.py` become SQLite tables + JSON API.
2. **Closed workflow engine** — a transition table; anything not in the table is
   rejected (HTTP 409) and recorded in `history`. Never invented in code.
3. **Notification outbox** — transitions queue rendered message text
   (WhatsApp-ready). The app never sends anything itself; a human copies it.
4. **Dashboard shell** — counts per status, recent history, pending outbox.

## Quickstart

```bash
# No install step. Python 3.10+ only, standard library.
cd apps/antrianku && python3 seed.py && python3 server.py
# open http://127.0.0.1:8001

cd apps/stokku && python3 seed.py && python3 server.py
# open http://127.0.0.1:8002

# Tests (25 tests, stdlib unittest)
python3 -m unittest discover -s tests -v
```

## Make a new app from the skeleton

```bash
python3 skeleton/create_app.py --spec .kiro/specs/<app>   # name + port from the spec
# or: python3 skeleton/create_app.py --name <app> --port 8001
# then fill in apps/<app>/config.py from .kiro/specs/<app>/
```

The generator scaffolds `bones.py` (vendored identical), `server.py`,
`seed.py`, `config.py` stub and a generic dashboard shell
(`static/index.html`) that works with any config — and
`tests/test_generator.py` smoke-tests a generated app end-to-end over HTTP.

The generator vendors `bones.py` **identical** into every app and scaffolds the
server + config stub. App behaviour lives only in `config.py`.

## Repo layout

```
.kiro/                  # Kiro usage evidence — specs, steering, hooks
├── steering/           # product.md, tech.md, structure.md
├── specs/              # bonestack-core / antrianku / stokku (requirements, design, tasks)
├── hooks/              # run-tests-on-save agent hook
└── settings/mcp.json
skeleton/               # bones.py core + create_app.py generator + shared CSS
apps/antrianku/         # App A — queue board
apps/stokku/            # App B — inventory
tests/                  # 25 unittest tests
KIRO-WRITEUP.md         # how Kiro was used (Devpost write-up)
KIRO-REVIEW.md          # Kiro agent's own spec-vs-code review (3 Dec retry pass) + resolution
```

## How Kiro was used

Spec-driven development, the way Kiro is designed to be used: steering docs set
the product/tech/structure rules, one spec folder per build unit
(requirements → design → tasks), an agent hook runs the test suite on save, and
the code follows the specs. Full honest account (including the one infrastructure
limitation we hit during the build) is in [KIRO-WRITEUP.md](KIRO-WRITEUP.md).

## License

MIT — see [LICENSE](LICENSE).
