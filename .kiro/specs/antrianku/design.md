# Spec: antrianku — Design

## Config (`config.py`)
- Entity `customer`: fields `name TEXT (required)`, `phone TEXT`,
  `service TEXT`, `number INTEGER`, `station TEXT` (default "Kursi 1").
- Initial status `waiting`. Workflow table:
  - `(waiting, call) -> called` + outbox template `called`
  - `(called, serve) -> serving`
  - `(serving, finish) -> done`
  - `(waiting, cancel) -> cancelled`
  - `(called, cancel) -> cancelled`
- Shop name constant: `"Barbershop Garrs"` (editable in config).
- Port `8001`.

## Queue numbers
`number` is assigned at create time as `MAX(number)+1` over today's rows
(`created_at` date = today). A fresh DB starts at 1. Numbers are never reused
after cancel — a cancelled number stays in history.

## Outbox template `called`
```
Halo {name}, giliran kamu nomor {number} di {shop} — silakan ke {station}. Balas OK kalau sudah di jalan.
```
Rendered at transition time from the row + shop name.

## Dashboard
`GET /api/dashboard` returns bone counts plus:
`{"now_serving": <number or null>, "done_today": n}` — computed from rows
with today's date. The page shows a big "NOW SERVING" number, the waiting
list in number order, and a pending-outbox panel with copy buttons.

## Testing
`tests/test_antrianku.py`: number sequencing, illegal `done → waiting`,
outbox text content, dashboard shape.
