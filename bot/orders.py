from __future__ import annotations

from typing import Any

from .client import BinanceFuturesClient, BinanceClientError
from .logging_config import setup_logger
from .validators import validate_order_params, ValidationError

logger = setup_logger("trading_bot.orders")


class OrderResult:
    """Lightweight container for a placed order response."""

    def __init__(self, raw: dict):
        self.raw = raw
        self.order_id: int = raw.get("orderId", 0)
        self.symbol: str = raw.get("symbol", "")
        self.status: str = raw.get("status", "")
        self.side: str = raw.get("side", "")
        self.order_type: str = raw.get("type", "")
        self.orig_qty: str = raw.get("origQty", "0")
        self.executed_qty: str = raw.get("executedQty", "0")
        self.avg_price: str = raw.get("avgPrice", "0")
        self.price: str = raw.get("price", "0")
        self.stop_price: str = raw.get("stopPrice", "0")
        self.time_in_force: str = raw.get("timeInForce", "")
        self.update_time: int = raw.get("updateTime", 0)

    def __str__(self) -> str:
        lines = [
            "─" * 48,
            f"  Order ID      : {self.order_id}",
            f"  Symbol        : {self.symbol}",
            f"  Side          : {self.side}",
            f"  Type          : {self.order_type}",
            f"  Status        : {self.status}",
            f"  Orig Qty      : {self.orig_qty}",
            f"  Executed Qty  : {self.executed_qty}",
            f"  Avg Price     : {self.avg_price}",
        ]
        if self.order_type == "LIMIT":
            lines.append(f"  Limit Price   : {self.price}")
            lines.append(f"  Time-in-Force : {self.time_in_force}")
        if self.order_type == "STOP_MARKET":
            lines.append(f"  Stop Price    : {self.stop_price}")
        lines.append("─" * 48)
        return "\n".join(lines)


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
) -> OrderResult:
    """
    Validate inputs, submit the order, and return an OrderResult.
    Raises ValidationError or BinanceClientError on failure.
    """
    # 1. Validate
    params = validate_order_params(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )

    # 2. Log the request summary
    logger.info(
        "Order request — symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
        params["symbol"],
        params["side"],
        params["type"],
        params["quantity"],
        params.get("price", "N/A"),
        params.get("stopPrice", "N/A"),
    )

    # 3. Submit
    raw = client.place_order(**params)

    return OrderResult(raw)
