# Trading Bot — Binance Futures Testnet (USDT-M)

A clean, structured Python CLI application that places orders on the Binance Futures Testnet.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, requests, error handling)
│   ├── orders.py          # Order placement logic + OrderResult container
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Shared logger (file + console handlers)
├── cli.py                 # CLI entry point (argparse sub-commands)
├── logs/
│   ├── market_order_sample.log
│   └── limit_order_sample.log
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1 — Get Testnet credentials

1. Visit <https://testnet.binancefuture.com> and create an account.
2. Go to **API Management** → generate a new key pair.
3. Copy **API Key** and **Secret Key**.

### 2 — Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3 — Configure credentials

```bash
cp .env.example .env
# Edit .env and fill in your keys:
#   BINANCE_API_KEY=xxxxx
#   BINANCE_API_SECRET=xxxxx
```

---

## Running the Bot

### Place a MARKET order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.001
```

### Place a LIMIT order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.001 --price 70000
```

### Place a STOP_MARKET order (bonus order type)

```bash
python cli.py place --symbol BTCUSDT --side BUY --type STOP_MARKET --qty 0.001 --stop-price 58000
```

### View open orders

```bash
python cli.py open-orders --symbol BTCUSDT
# or all symbols:
python cli.py open-orders
```

### View account balance & positions

```bash
python cli.py account
```

---

## Example Output

```
══════════════════════════════════════════════════
  ORDER REQUEST SUMMARY
══════════════════════════════════════════════════
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
══════════════════════════════════════════════════

  ORDER RESPONSE
────────────────────────────────────────────────
  Order ID      : 4751823901
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67842.50
────────────────────────────────────────────────

✅  Order placed successfully  (orderId=4751823901)
```

---

## Logging

All activity is logged to `logs/trading_bot_YYYYMMDD.log`.

- **DEBUG** entries: full request params and raw API response bodies.
- **INFO** entries: order summaries, results, command invocations.
- **ERROR** entries: validation failures, API errors, network issues.

Console output shows INFO and above only (no noise).

---

## Validation Rules

| Field | Rule |
|-------|------|
| symbol | Alphabetic, non-empty (e.g. `BTCUSDT`) |
| side | Must be `BUY` or `SELL` (case-insensitive) |
| type | Must be `MARKET`, `LIMIT`, or `STOP_MARKET` |
| quantity | Positive decimal number |
| price | Required for `LIMIT`; must be > 0 |
| stop-price | Required for `STOP_MARKET`; must be > 0 |

---

## Error Handling

| Scenario | Behaviour |
|----------|-----------|
| Missing API keys | Clear message + exit 1 |
| Invalid CLI input | Argparse error + usage hint |
| Failed validation | `[VALIDATION ERROR]` message + exit 1 |
| API error (e.g. -1121 bad symbol) | `[API ERROR]` with Binance message + exit 1 |
| Network timeout / connection refused | `[API ERROR]` with network reason + exit 1 |

---

## Assumptions

- Only **USDT-M** Futures testnet is targeted (`https://testnet.binancefuture.com`).
- Credentials are loaded from environment variables or a `.env` file (via `python-dotenv`).
- No `python-binance` dependency — direct REST calls using `requests` for transparency and portability.
- `LIMIT` orders use `timeInForce=GTC` by default.
- Quantity precision must match the symbol's `LOT_SIZE` filter on the exchange; the bot passes the value as-is (no auto-rounding). Use `python cli.py` exchange-info for precision details if needed.

---

## Requirements

```
requests>=2.31.0
python-dotenv>=1.0.0
```

Python 3.10+ recommended (uses `str | None` union syntax).
