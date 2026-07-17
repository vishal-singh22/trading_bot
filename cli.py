#!/usr/bin/env python3
"""
CLI entry point for the simplified Binance Futures Testnet trading bot.

Usage examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000

API credentials are read from environment variables (see README.md):
    BINANCE_TESTNET_API_KEY
    BINANCE_TESTNET_API_SECRET
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BASE_URL, BinanceAPIError, BinanceNetworkError, FuturesTestnetClient
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import ValidationError, validate_order_request

load_dotenv()  # reads .env in the current working directory, if present
logger = setup_logging()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "market", "limit"], help="Order type",
    )
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument("--price", required=False, type=float, default=None,
                         help="Limit price (required for LIMIT orders)")
    return parser.parse_args()


def build_client() -> FuturesTestnetClient:
    api_key = os.environ.get("BINANCE_TESTNET_API_KEY")
    api_secret = os.environ.get("BINANCE_TESTNET_API_SECRET")
    base_url = os.environ.get("BINANCE_TESTNET_BASE_URL", BASE_URL)
    if not api_key or not api_secret:
        print(
            "ERROR: Missing API credentials.\n"
            "  1. Copy .env.example to .env\n"
            "  2. Fill in BINANCE_TESTNET_API_KEY and BINANCE_TESTNET_API_SECRET\n"
            "See README.md for how to obtain these from Binance Demo Trading.",
            file=sys.stderr,
        )
        sys.exit(1)
    return FuturesTestnetClient(api_key, api_secret, base_url=base_url)


def print_summary(request: dict):
    print("\n--- Order Request Summary ---")
    for key, value in request.items():
        if value is not None:
            print(f"  {key:10}: {value}")
    print("------------------------------")


def print_response(response: dict):
    print("\n--- Order Response ---")
    print(f"  orderId     : {response.get('orderId')}")
    print(f"  status      : {response.get('status')}")
    print(f"  executedQty : {response.get('executedQty')}")
    print(f"  avgPrice    : {response.get('avgPrice')}")
    print("-----------------------")


def main():
    args = parse_args()

    # Early, friendly validation before we even build the API client.
    try:
        symbol, side, order_type, quantity, price = validate_order_request(
            args.symbol, args.side, args.order_type, args.quantity, args.price
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"\n❌ Invalid input: {exc}")
        sys.exit(1)

    client = build_client()

    print_summary({
        "symbol": symbol, "side": side, "type": order_type,
        "quantity": quantity, "price": price,
    })

    result = place_order(client, symbol, side, order_type, quantity, price)

    if result.success:
        print_response(result.response)
        print(f"\n✅ SUCCESS: {order_type} {side} order for {quantity} {symbol} placed.")
    else:
        print(f"\n❌ FAILED: {result.error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
