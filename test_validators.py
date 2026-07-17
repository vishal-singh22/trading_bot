"""
Lightweight tests for the validation layer. Run with:
    python -m pytest test_validators.py
or simply:
    python test_validators.py
"""

from bot.validators import ValidationError, validate_order_request


def test_valid_market_order():
    symbol, side, otype, qty, price = validate_order_request("btcusdt", "buy", "market", "0.01")
    assert symbol == "BTCUSDT"
    assert side == "BUY"
    assert otype == "MARKET"
    assert qty == 0.01
    assert price is None


def test_valid_limit_order():
    symbol, side, otype, qty, price = validate_order_request("ethusdt", "SELL", "limit", 1, "3000")
    assert price == 3000.0


def test_limit_requires_price():
    try:
        validate_order_request("BTCUSDT", "BUY", "LIMIT", 0.01, None)
        assert False, "expected ValidationError"
    except ValidationError:
        pass


def test_rejects_negative_quantity():
    try:
        validate_order_request("BTCUSDT", "BUY", "MARKET", -1)
        assert False, "expected ValidationError"
    except ValidationError:
        pass


def test_rejects_bad_side():
    try:
        validate_order_request("BTCUSDT", "HOLD", "MARKET", 1)
        assert False, "expected ValidationError"
    except ValidationError:
        pass


if __name__ == "__main__":
    tests = [
        test_valid_market_order,
        test_valid_limit_order,
        test_limit_requires_price,
        test_rejects_negative_quantity,
        test_rejects_bad_side,
    ]
    for t in tests:
        t()
        print(f"PASSED: {t.__name__}")
    print("\nAll tests passed.")
