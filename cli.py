#!/usr/bin/env python3
"""
Trading Bot CLI – Binance Futures Testnet (USDT-M)

Usage examples:
  # Market BUY
  python cli.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit SELL
  python cli.py order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 95000

  # Stop-Market BUY
  python cli.py order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.01 --stop-price 90000

  # Query open orders
  python cli.py open-orders --symbol BTCUSDT

  # Show account balances
  python cli.py account
"""

from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal
from pathlib import Path

# Allow running from repo root without installing
sys.path.insert(0, os.path.dirname(__file__))

# ── Auto-load .env file ──────────────────────────────────────────
# Looks for a .env file in the same folder as cli.py.
# If python-dotenv is installed, it loads it properly.
# If not, it falls back to a simple manual parser — so the bot
# always works even without installing python-dotenv.
def _load_env_file():
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        return  # no .env file — that's fine, env vars may already be set

    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
    except ImportError:
        # Fallback: manual .env parser (no external library needed)
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                # Only set if not already in environment
                if key and key not in os.environ:
                    os.environ[key] = value

_load_env_file()
# ────────────────────────────────────────────────────────────────

from bot.client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from bot.logging_config import setup_logging, get_logger
from bot.orders import place_order, print_result
from bot.validators import validate_all


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------


def cmd_order(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'order' sub-command."""
    logger = get_logger("cli.order")

    # Validate inputs
    try:
        validated = validate_all(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"\n⚠️  Validation error: {exc}\n")
        logger.error("Validation failed: %s", exc)
        return 1

    # Echo request summary
    SEPARATOR = "─" * 54
    print(f"\n📋  Order Request Summary")
    print(SEPARATOR)
    print(f"  Symbol        : {validated['symbol']}")
    print(f"  Side          : {validated['side']}")
    print(f"  Type          : {validated['order_type']}")
    print(f"  Quantity      : {validated['quantity']}")
    if validated["price"] is not None:
        print(f"  Price         : {validated['price']}")
    if validated["stop_price"] is not None:
        print(f"  Stop Price    : {validated['stop_price']}")
    if validated["order_type"] == "LIMIT":
        print(f"  Time-In-Force : {args.time_in_force}")
    print(SEPARATOR)

    logger.info(
        "Submitting order | symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        validated["symbol"],
        validated["side"],
        validated["order_type"],
        validated["quantity"],
        validated["price"] or "N/A",
        validated["stop_price"] or "N/A",
    )

    result = place_order(
        client=client,
        symbol=validated["symbol"],
        side=validated["side"],
        order_type=validated["order_type"],
        quantity=validated["quantity"],
        price=validated["price"],
        stop_price=validated["stop_price"],
        time_in_force=args.time_in_force,
        reduce_only=args.reduce_only,
    )

    print_result(result, verbose=args.verbose)
    return 0 if result.success else 1


def cmd_open_orders(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'open-orders' sub-command."""
    logger = get_logger("cli.open_orders")
    symbol = args.symbol.upper() if args.symbol else None

    try:
        orders = client.get_open_orders(symbol=symbol)
    except (BinanceAPIError, BinanceNetworkError) as exc:
        print(f"\n❌  Failed to fetch open orders: {exc}\n")
        logger.error("Failed to fetch open orders: %s", exc)
        return 1

    if not orders:
        print("\n  No open orders found.\n")
        return 0

    SEPARATOR = "─" * 70
    print(f"\n📂  Open Orders ({len(orders)} found)")
    print(SEPARATOR)
    for o in orders:
        print(
            f"  [{o.get('orderId')}] {o.get('symbol')} | {o.get('side')} {o.get('type')} "
            f"| qty={o.get('origQty')} price={o.get('price')} | {o.get('status')}"
        )
    print(SEPARATOR)
    return 0


def cmd_account(args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'account' sub-command."""
    logger = get_logger("cli.account")

    try:
        account = client.get_account()
    except (BinanceAPIError, BinanceNetworkError) as exc:
        print(f"\n❌  Failed to fetch account: {exc}\n")
        logger.error("Failed to fetch account: %s", exc)
        return 1

    SEPARATOR = "─" * 54
    print(f"\n💼  Account Summary")
    print(SEPARATOR)
    print(f"  Total Wallet Balance : {account.get('totalWalletBalance')} USDT")
    print(f"  Available Balance    : {account.get('availableBalance')} USDT")
    print(f"  Unrealized PnL       : {account.get('totalUnrealizedProfit')} USDT")
    print(SEPARATOR)

    assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if assets:
        print(f"\n  Non-zero Assets:")
        for a in assets:
            print(f"    {a['asset']}: {a['walletBalance']} (available: {a['availableBalance']})")
    return 0


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet (USDT-M) trading bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable DEBUG logging to console and verbose output",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Binance API key (default: BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=None,
        help="Binance API secret (default: BINANCE_API_SECRET env var)",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # --- order ---
    p_order = sub.add_parser("order", help="Place a new futures order")
    p_order.add_argument("--symbol", "-s", required=True, help="Trading pair (e.g. BTCUSDT)")
    p_order.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        help="Order side",
    )
    p_order.add_argument(
        "--type", "-t",
        required=True,
        dest="type",
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        help="Order type",
    )
    p_order.add_argument("--quantity", "-q", required=True, help="Order quantity")
    p_order.add_argument("--price", "-p", default=None, help="Limit price (required for LIMIT)")
    p_order.add_argument(
        "--stop-price",
        default=None,
        help="Stop price (required for STOP_MARKET)",
    )
    p_order.add_argument(
        "--time-in-force",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    p_order.add_argument(
        "--reduce-only",
        action="store_true",
        help="Reduce-only order (closes existing position)",
    )

    # --- open-orders ---
    p_open = sub.add_parser("open-orders", help="List open orders")
    p_open.add_argument("--symbol", "-s", default=None, help="Filter by symbol")

    # --- account ---
    sub.add_parser("account", help="Show account balance summary")

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(verbose=args.verbose)
    logger = get_logger("cli")

    logger.debug("CLI invoked with args: %s", vars(args))

    # Build client
    try:
        client = BinanceFuturesClient(
            api_key=args.api_key,
            api_secret=args.api_secret,
        )
    except ValueError as exc:
        print(f"\n❌  Configuration error: {exc}\n")
        logger.error("Client init failed: %s", exc)
        return 1

    # Dispatch
    dispatch = {
        "order": cmd_order,
        "open-orders": cmd_open_orders,
        "account": cmd_account,
    }

    handler = dispatch.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    return handler(args, client)


if __name__ == "__main__":
    sys.exit(main())
