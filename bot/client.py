import hashlib
import hmac
import time
import urllib.parse
from typing import Any

import requests

from .logging_config import setup_logger

logger = setup_logger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Wraps API-level and network-level errors."""

    def __init__(self, message: str, status_code: int | None = None, api_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.api_code = api_code


class BinanceFuturesClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })
        logger.debug("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        query_string = urllib.parse.urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, params: dict | None = None, signed: bool = False) -> Any:
        params = params or {}
        url = f"{self.base_url}{path}"

        if signed:
            params = self._sign(params)

        logger.debug("REQUEST  %s %s  params=%s", method.upper(), url, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=10)
            elif method.upper() == "POST":
                response = self.session.post(url, data=params, timeout=10)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.ConnectionError as exc:
            logger.error("Network error reaching %s: %s", url, exc)
            raise BinanceClientError(f"Network error: {exc}") from exc
        except requests.exceptions.Timeout as exc:
            logger.error("Request to %s timed out: %s", url, exc)
            raise BinanceClientError(f"Request timed out: {exc}") from exc

        logger.debug("RESPONSE %s %s  body=%s", response.status_code, url, response.text[:500])

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response from %s: %s", url, response.text[:200])
            raise BinanceClientError(f"Non-JSON response (HTTP {response.status_code})", status_code=response.status_code)

        if not response.ok or (isinstance(data, dict) and "code" in data and data["code"] != 200):
            api_code = data.get("code") if isinstance(data, dict) else None
            msg = data.get("msg", str(data)) if isinstance(data, dict) else str(data)
            logger.error("API error (HTTP %s, code %s): %s", response.status_code, api_code, msg)
            raise BinanceClientError(
                f"API error [{api_code}]: {msg}",
                status_code=response.status_code,
                api_code=api_code,
            )

        return data

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def get_account_info(self) -> dict:
        """Fetch futures account info (balance, positions)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def get_exchange_info(self) -> dict:
        """Fetch exchange trading rules (no auth required)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def place_order(self, **order_params) -> dict:
        """
        Place a new order.  order_params are the validated fields produced by
        validators.validate_order_params().
        """
        logger.info("Placing order: %s", order_params)
        result = self._request("POST", "/fapi/v1/order", params=order_params, signed=True)
        logger.info("Order placed successfully: orderId=%s status=%s", result.get("orderId"), result.get("status"))
        return result

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an open order by orderId."""
        params = {"symbol": symbol, "orderId": order_id}
        logger.info("Cancelling order %s on %s", order_id, symbol)
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)

    def get_open_orders(self, symbol: str | None = None) -> list:
        """Fetch all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)
