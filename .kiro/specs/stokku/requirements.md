# Spec: stokku — Requirements

## Introduction
StokKu is the BoneStack proof for a warung / small shop: inventory with
low-stock alerts. Items are tracked, stock moves through a restock workflow,
and the outbox produces the daily restock list the owner copies to their
supplier on WhatsApp. It is App B of the Skeleton Crew entry.

## Requirements

### REQ-STK-1: Item CRUD
The owner SHALL add items (name, sku, stock, min_stock, price) and edit
stock levels.
- **Acceptance:** creating an item with stock below min_stock immediately
  shows status `low`; otherwise `ok`.

### REQ-STK-2: Restock workflow
An item SHALL move only along `ok → low → ordered → ok`, plus
`low → ok` (manual restock without ordering).
- **Acceptance:** `ok → ordered` is rejected (409) — an item must be `low`
  first; `ordered → ok` succeeds and clears the alert.

### REQ-STK-3: Restock list message
When an item moves `low → ordered`, the outbox SHALL queue one line:
"ORDER: {name} ({sku}) — stok {stock}, minimal {min_stock}. Tolong kirim {qty}."
where `qty = max(min_stock * 2 - stock, 1)`.
- **Acceptance:** the queued text contains name, sku and a positive qty.

### REQ-STK-4: Daily restock list
The dashboard SHALL show: items low count, total inventory value
(sum stock × price), and the pending restock list.
- **Acceptance:** `GET /api/dashboard` returns all three; the page renders
  them and auto-refreshes every 15 seconds.

### REQ-STK-5: Seed demo data
The app SHALL ship a seed script that loads 8 realistic warung items,
3 of them below minimum stock.
- **Acceptance:** after `python3 seed.py`, the board shows 3 low items and a
  positive inventory value.
