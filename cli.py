#!/usr/bin/env python3
"""
Trading Bot CLI — Binance Futures Testnet
Usage examples:
  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --qty 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --qty 0.001 --price 50000
  python cli.py place --symbol BTCUSDT --side BUY  --type STOP_MARKET --qty 0.001 --stop-price 58000
  python cli.py open-orders --symbol BTCUSDT
  python cli.py account
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.logging_config import setup_logger
from bot.orders import place_order
from bot.validators import ValidationError

load_dotenv()

logger = setup_logger("trading_bot.cli")


# ──────────────────────────────────────────────────────────────────────────────
#  Helpers
# ──────────────────────────────────────────────────────────────────────────────

def get_client() -> BinanceFuturesClient:
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n[ERROR] BINANCE_API_KEY and BINANCE_API_SECRET must be set.\n"
            "  Export them as environment variables or add them to a .env file.\n"
            "  Example:\n"
            "    BINANCE_API_KEY=your_key\n"
            "    BINANCE_API_SECRET=your_secret\n"
        )
        sys.exit(1)

    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


# ──────────────────────────────────────────────────────────────────────────────
#  Sub-command handlers
# ──────────────────────────────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace) -> None:
    client = get_client()

    # Print request summary
    print("\n" + "═" * 50)
    print("  ORDER REQUEST SUMMARY")
    print("═" * 50)
    print(f"  Symbol     : {args.symbol}")
    print(f"  Side       : {args.side}")
    print(f"  Type       : {args.type}")
    print(f"  Quantity   : {args.qty}")
    if args.price:
        print(f"  Price      : {args.price}")
    if args.stop_price:
        print(f"  Stop Price : {args.stop_price}")
    print("═" * 50 + "\n")

    logger.info(
        "CLI place — symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        args.symbol, args.side, args.type, args.qty, args.price, args.stop_price,
    )

    try:
        result = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=str(args.qty),
            price=str(args.price) if args.price else None,
            stop_price=str(args.stop_price) if args.stop_price else None,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        print(f"\n[VALIDATION ERROR] {exc}\n")
        sys.exit(1)
    except BinanceClientError as exc:
        logger.error("API/network error: %s", exc)
        print(f"\n[API ERROR] {exc}\n")
        sys.exit(1)

    print("\n  ORDER RESPONSE")
    print(result)
    print(f"\n✅  Order placed successfully  (orderId={result.order_id})\n")


def cmd_open_orders(args: argparse.Namespace) -> None:
    client = get_client()
    symbol = args.symbol.strip().upper() if args.symbol else None

    logger.info("Fetching open orders (symbol=%s)", symbol or "ALL")
    try:
        orders = client.get_open_orders(symbol=symbol)
    except BinanceClientError as exc:
        logger.error("Failed to fetch open orders: %s", exc)
        print(f"\n[API ERROR] {exc}\n")
        sys.exit(1)

    if not orders:
        print("\nNo open orders found.\n")
        return

    print(f"\nOpen orders ({len(orders)}):")
    for o in orders:
        print(
            f"  orderId={o.get('orderId')}  {o.get('symbol')}  "
            f"{o.get('side')} {o.get('type')}  qty={o.get('origQty')}  "
            f"price={o.get('price')}  status={o.get('status')}"
        )
    print()


def cmd_account(args: argparse.Namespace) -> None:
    client = get_client()
    logger.info("Fetching account info")
    try:
        info = client.get_account_info()
    except BinanceClientError as exc:
        logger.error("Failed to fetch account info: %s", exc)
        print(f"\n[API ERROR] {exc}\n")
        sys.exit(1)

    total_balance = info.get("totalWalletBalance", "N/A")
    available = info.get("availableBalance", "N/A")
    unrealized_pnl = info.get("totalUnrealizedProfit", "N/A")

    print("\n" + "═" * 40)
    print("  FUTURES ACCOUNT SUMMARY")
    print("═" * 40)
    print(f"  Total Wallet Balance : {total_balance} USDT")
    print(f"  Available Balance    : {available} USDT")
    print(f"  Unrealized PnL       : {unrealized_pnl} USDT")
    positions = [p for p in info.get("positions", []) if float(p.get("positionAmt", 0)) != 0]
    if positions:
        print(f"\n  Open Positions ({len(positions)}):")
        for p in positions:
            print(
                f"    {p['symbol']}  amt={p['positionAmt']}  "
                f"entryPrice={p['entryPrice']}  unrealizedProfit={p['unrealizedProfit']}"
            )
    print("═" * 40 + "\n")


# ──────────────────────────────────────────────────────────────────────────────
#  Argument parser
# ──────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ── place ──────────────────────────────────────────────────────────────
    place = sub.add_parser("place", help="Place a new order")
    place.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    place.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        type=str.upper, help="BUY or SELL"
    )
    place.add_argument(
        "--type", required=True, choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper, dest="type", help="Order type"
    )
    place.add_argument("--qty", required=True, type=float, help="Order quantity")
    place.add_argument("--price", type=float, default=None, help="Limit price (required for LIMIT)")
    place.add_argument("--stop-price", type=float, default=None, dest="stop_price",
                       help="Stop price (required for STOP_MARKET)")
    place.set_defaults(func=cmd_place)

    # ── open-orders ────────────────────────────────────────────────────────
    oo = sub.add_parser("open-orders", help="List open orders")
    oo.add_argument("--symbol", default=None, help="Filter by symbol (optional)")
    oo.set_defaults(func=cmd_open_orders)

    # ── account ────────────────────────────────────────────────────────────
    acc = sub.add_parser("account", help="Show account balance and positions")
    acc.set_defaults(func=cmd_account)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
