"""
Order orchestration layer: sits between the CLI and the API client.

Responsible for validating input, calling the client, and formatting
output — the CLI stays thin and the client stays a pure API wrapper.
"""

import logging

from .client import BinanceAPIError, BinanceNetworkError, FuturesTestnetClient
from .validators import ValidationError, validate_order_request

logger = logging.getLogger("trading_bot.orders")


class OrderResult:
    """Simple container so callers (CLI, tests) get a consistent shape back."""

    def __init__(self, success: bool, request: dict, response: dict = None, error: str = None):
        self.success = success
        self.request = request
        self.response = response
        self.error = error


def place_order(client: FuturesTestnetClient, symbol: str, side: str, order_type: str,
                 quantity, price=None) -> OrderResult:
    """Validate input, submit the order, and return a structured result."""
    request_summary = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
        "price": price,
    }

    try:
        symbol, side, order_type, quantity, price = validate_order_request(
            symbol, side, order_type, quantity, price
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        return OrderResult(success=False, request=request_summary, error=str(exc))

    request_summary = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
        "price": price,
    }

    try:
        response = client.place_order(symbol, side, order_type, quantity, price)
        return OrderResult(success=True, request=request_summary, response=response)
    except BinanceAPIError as exc:
        logger.error("Order rejected by API: %s", exc)
        return OrderResult(success=False, request=request_summary, error=f"API error: {exc.payload}")
    except BinanceNetworkError as exc:
        logger.error("Network failure while placing order: %s", exc)
        return OrderResult(success=False, request=request_summary, error=f"Network error: {exc}")
