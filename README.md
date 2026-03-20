# 🤖 Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI trading bot for the Binance USDT-M Futures Testnet.

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, retry, error handling)
│   ├── orders.py          # Order placement logic + result formatting
│   ├── validators.py      # CLI input validation
│   └── logging_config.py  # Rotating file + console logging
├── cli.py                 # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log    # Auto-created; rotates at 5 MB
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Clone / extract the project

```bash
git clone <repo-url>
cd trading_bot
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create a Binance Futures Testnet account

1. Visit https://testnet.binancefuture.com
2. Log in with GitHub and click **"API Key"** to generate credentials.
3. Copy your **API Key** and **Secret Key**.

### 5. Set credentials as environment variables

```bash
# Linux / macOS
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_secret_key_here"

# Windows (PowerShell)
$env:BINANCE_API_KEY = "your_api_key_here"
$env:BINANCE_API_SECRET = "your_secret_key_here"
```

> Alternatively, pass `--api-key` and `--api-secret` flags directly (see below).

---

## Usage

### General syntax

```
python cli.py [--verbose] <command> [options]
```

### Place a Market order

```bash
# BUY 0.01 BTC at market price
python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# SELL 0.5 ETH at market price
python cli.py order --symbol ETHUSDT --side SELL --type MARKET --quantity 0.5
```

### Place a Limit order

```bash
# BUY 0.01 BTC if price drops to 80,000
python cli.py order --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 80000

# SELL 0.01 BTC when price hits 85,000 (Good-Till-Cancelled)
python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 85000

# IOC Limit order
python cli.py order --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 82000 --time-in-force IOC
```

### Place a Stop-Market order (bonus)

```bash
# Trigger a market sell if BTCUSDT falls to 78,000
python cli.py order --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 78000
```

### View open orders

```bash
# All open orders
python cli.py open-orders

# Filtered by symbol
python cli.py open-orders --symbol BTCUSDT
```

### View account summary

```bash
python cli.py account
```

### Enable verbose / debug output

```bash
python cli.py --verbose order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

---

## Sample Output

**Market BUY:**
```
📋  Order Request Summary
──────────────────────────────────────────────────────
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Quantity      : 0.01
──────────────────────────────────────────────────────

✅  Order placed successfully
──────────────────────────────────────────────────────
  Order ID      : 4751823906
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.01
  Executed Qty  : 0.01
  Avg / Set Price: 83241.40
──────────────────────────────────────────────────────
```

**Limit SELL:**
```
✅  Order placed successfully
──────────────────────────────────────────────────────
  Order ID      : 4751824107
  Symbol        : BTCUSDT
  Side          : SELL
  Type          : LIMIT
  Status        : NEW
  Orig Qty      : 0.01
  Executed Qty  : 0
  Avg / Set Price: 85000
  Time-In-Force : GTC
──────────────────────────────────────────────────────
```

---

## Logging

Logs are written to `logs/trading_bot.log` (rotating at 5 MB, 3 backups kept).

Every log entry includes:
- Timestamp (ISO 8601)
- Level (DEBUG / INFO / ERROR)
- Logger name (module-level)
- Message

DEBUG lines capture raw API request params and truncated response bodies.  
INFO lines record human-readable order lifecycle events.  
ERROR lines record API error codes/messages and network failures.

---

## Assumptions

1. **One-way position mode** – `positionSide` defaults to `BOTH`. If your testnet account uses hedge mode, pass `--position-side LONG` or `SHORT` (not currently a CLI flag; edit `cli.py` if needed).
2. **Quantity precision** – The bot sends quantities as-is. If Binance returns a filter error (e.g., `LOT_SIZE`), adjust your `--quantity` to match the symbol's step size.
3. **Testnet only** – The base URL is hardcoded to `https://testnet.binancefuture.com`. To target mainnet, set the `BINANCE_BASE_URL` env var or modify `client.py`.
4. **No persistent state** – The bot is stateless; each run is independent.

---

## Dependencies

| Package   | Purpose                          |
|-----------|----------------------------------|
| requests  | HTTP client                      |
| urllib3   | Retry logic (via requests)       |

Python ≥ 3.8 required (uses `dataclasses`, `f-strings`, `from __future__ import annotations`).
