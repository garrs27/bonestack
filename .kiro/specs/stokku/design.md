# Spec: stokku — Design

## Config (`config.py`)
- Entity `item`: fields `name TEXT (required)`, `sku TEXT`, `stock INTEGER`,
  `min_stock INTEGER`, `price REAL`.
- Initial status is **derived at create**: `low` if `stock < min_stock`,
  else `ok`. (The only bone that derives initial status — implemented as a
  `derive_status` hook in config, called by the core before insert.)
- Workflow table:
  - `(ok, flag-low) -> low` (manual flag; normally derived, kept for parity)
  - `(low, order) -> ordered` + outbox template `order`
  - `(ordered, receive) -> ok`
  - `(low, restock) -> ok`
- Port `8002`.

## Stock edits
`POST /api/item/<id>/set-stock` with `{"stock": n}` updates stock and
re-derives status (`low` if below min, else `ok` — unless status is
`ordered`, which only `receive` clears). This is an app-level endpoint
implemented in `server.py` on top of the bones.

## Outbox template `order`
```
ORDER: {name} ({sku}) — stok {stock}, minimal {min_stock}. Tolong kirim {qty}.
```
`qty = max(min_stock * 2 - stock, 1)`, computed at transition time.

## Dashboard
`GET /api/dashboard` returns bone counts plus:
`{"low_count": n, "inventory_value": sum(stock*price)}`. The page shows the
value in Rupiah formatting, the low-stock table, and the pending restock list
with copy buttons.

## Testing
`tests/test_stokku.py`: derived initial status, illegal `ok → ordered`,
order message qty math, dashboard value computation.
