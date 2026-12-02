# BoneStack — Product Steering

## What BoneStack is
BoneStack is a **spec-first skeleton for micro-business apps**: clone the bones,
edit one Kiro spec, and the app regrows its flesh. It proves its flexibility with
two completely different apps built from the same skeleton:

- **AntrianKu** — queue & appointment board for a barbershop / small clinic.
- **StokKu** — warung / small-shop inventory with low-stock alerts.

## Audience (real, nameable)
Indonesian micro-businesses: warung owners, barbershops, small clinics. They run
on one cheap phone or an old laptop, often offline or on flaky mobile data. They
need software that starts with one command, needs no account, no cloud, no
monthly bill, and speaks their workflow — not a SaaS dashboard designed for a
startup in another country.

## Principles
1. **Zero build step, zero dependencies.** Python 3 standard library only
   (`http.server`, `sqlite3`, `json`). If it needs `pip install`, it is wrong.
2. **One command to run.** `python3 server.py` and the app is live on localhost.
   Data lives in a local SQLite file next to the app — the owner owns it.
3. **Same bones, different creatures.** Every app is the same four bones:
   entity CRUD, a status workflow engine, a notification outbox, a one-page
   dashboard shell. What changes is the spec, not the skeleton.
4. **Spec is the source of truth.** A new app starts as a spec edit
   (`.kiro/specs/<app>/`), and the code follows the spec — never the reverse.
5. **Offline-first.** No external API calls at runtime. No accounts, no tracking.
6. **Honest messages.** The outbox renders messages as plain shareable text
   (WhatsApp-ready format) — the app never pretends to send anything itself.

## Non-goals
- No user accounts / auth. Single-operator tool.
- No payments, no cloud sync, no mobile app.
- No framework upgrades, no npm, no Docker to run it.
