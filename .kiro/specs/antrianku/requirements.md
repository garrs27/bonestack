# Spec: antrianku — Requirements

## Introduction
AntrianKu is the BoneStack proof for a barbershop / small clinic: a queue &
appointment board. A customer takes a number; staff call, serve, and finish
them; the outbox produces the "your turn is next" text the staff copy to
WhatsApp. It is App A of the Skeleton Crew entry.

## Requirements

### REQ-ANT-1: Take a number
Staff SHALL add a customer (name, phone, service) and the app assigns the
next queue number for today automatically.
- **Acceptance:** two consecutive adds get numbers N and N+1; numbers restart
  from 1 when the queue is empty at day start (fresh DB).

### REQ-ANT-2: Queue workflow
A queue entry SHALL move only along
`waiting → called → serving → done`, plus `waiting/called → cancelled`.
- **Acceptance:** `done → waiting` is rejected (409); `called → cancelled`
  succeeds; every move appears in history.

### REQ-ANT-3: "Your turn" message
When an entry moves `waiting → called`, the outbox SHALL queue:
"Halo {name}, giliran kamu nomor {number} di {shop} — silakan ke {station}.
Balas OK kalau sudah di jalan."
- **Acceptance:** the queued text contains the customer's name and number;
  no message is queued for other transitions.

### REQ-ANT-4: Board view
The dashboard SHALL show: waiting count, now-serving number, today's done
count, and the full queue in number order.
- **Acceptance:** `GET /api/dashboard` returns all four; the page renders
  them and auto-refreshes every 15 seconds.

### REQ-ANT-5: Seed demo data
The app SHALL ship a seed script that loads 6 realistic demo customers.
- **Acceptance:** after `python3 seed.py`, the board shows 6 waiting entries
  numbered 1–6.
