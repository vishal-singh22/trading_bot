"""
Thin wrapper around the Binance Futures (USDT-M) Testnet REST API.

Implemented with plain `requests` + HMAC-SHA256 signing rather than the
python-binance library so the signing/auth flow is explicit and there is
one less third-party dependency to install. Swapping this for
python-binance later would only require changing this file.
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

# Binance migrated Futures Testnet ("Demo Trading") to this domain.
# If your credentials were issued under the older testnet.binancefuture.com
# flow, double check Binance's current docs in case the domain differs.
BASE_URL = "https://demo-fapi.binance.com"
ORDER_ENDPOINT = "/fapi/v1/order"
ACCOUNT_ENDPOINT = "/fapi/v2/account"
RECV_WINDOW = 5000
TIMEOUT_SECONDS = 10


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.payload = payload
        super().__init__(f"Binance API error [{status_code}]: {payload}")


class BinanceNetworkError(Exception):
    """Raised when the request could not reach Binance at all."""


class FuturesTestnetClient:
    """Minimal signed REST client for Binance Futures Testnet."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must be provided.")
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign(self, params: dict) -> str:
        query_string = urlencode(params)
        signature = hmac.new(self.api_secret, query_string.encode(), hashlib.sha256).hexdigest()
        return signature

    def _signed_request(self, method: str, endpoint: str, params: dict):
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW
        params["signature"] = self._sign(params)

        url = self.base_url + endpoint
        logger.debug("REQUEST %s %s | params=%s", method, url, {k: v for k, v in params.items() if k != "signature"})

        try:
            response = self.session.request(method, url, params=params, timeout=TIMEOUT_SECONDS)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR %s %s | %s", method, url, exc)
            raise BinanceNetworkError(str(exc)) from exc

        logger.debug("RESPONSE %s %s | status=%s body=%s", method, url, response.status_code, response.text)

        if not response.ok:
            logger.error("API ERROR %s %s | status=%s body=%s", method, url, response.status_code, response.text)
            try:
                payload = response.json()
            except ValueError:
                payload = response.text
            raise BinanceAPIError(response.status_code, payload)

        try:
            return response.json()
        except ValueError as exc:
            # Binance normally always returns JSON on 2xx. If we get here,
            # something between us and Binance (proxy, WAF, captive portal,
            # DNS hijack) intercepted the request and returned HTML/empty
            # content instead. Surface the raw body so it's diagnosable.
            logger.error(
                "Got HTTP %s but body is not valid JSON. Raw body (first 500 chars): %s",
                response.status_code, response.text[:500],
            )
            raise BinanceAPIError(
                response.status_code,
                f"Non-JSON response received: {response.text[:200]!r}",
            ) from exc

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price: float = None):
        """
        Place a MARKET or LIMIT order on Futures Testnet.

        LIMIT orders are sent as GTC (Good-Til-Cancelled) time in force,
        the standard default for this order type.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = "GTC"

        logger.info("Placing %s %s order: symbol=%s qty=%s price=%s", order_type, side, symbol, quantity, price)
        result = self._signed_request("POST", ORDER_ENDPOINT, params)
        logger.info(
            "Order placed: orderId=%s status=%s executedQty=%s",
            result.get("orderId"), result.get("status"), result.get("executedQty"),
        )
        return result

    def get_account_info(self):
        """Fetch futures account info (useful for a quick connectivity check)."""
        return self._signed_request("GET", ACCOUNT_ENDPOINT, {})