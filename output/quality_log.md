# Quality log

- Input: `data/retail-sales-raw.csv`  (never modified)
- Output folder: `output`

## Row reconciliation

| Step | Rows |
|---|---|
| Rows in raw file | 525 |
| Exact duplicates removed (first copy kept) | 25 |
| Quarantined (rule violations) | 17 |
| Accepted into clean_sales.csv | 483 |
| **accepted + duplicates + quarantined = rows in** | **OK** (483+25+17=525) |

## Quarantine reasons (a row can have more than one)

- invalid date: 10
- missing unit_price: 8

## Other checks

- Category labels changed by trimming/whitespace collapse: 8
- Category case variants still present (not changed): {'office': ['Office', 'office'], 'electronics': ['Electronics', 'electronics'], 'home': ['Home', 'home'], 'accessories': ['Accessories', 'accessories']}
- Accepted rows sharing an order_id with another row but with different content (kept, flagged `order_id_repeated`): 0  -> see order_id_repeats.csv
- Returned rows (kept, revenue left blank): 39
- Accepted rows with blank/invalid unit_cost (kept, warning only): 0
- Accepted rows with blank region (kept, warning only): 0
- Revenue (quantity x unit_price, non-returned accepted rows): 699180.00
