"""
Order placement logic — sits between the CLI and the raw client.

Responsible for:
- Formatting validated params into API-ready strings
- Calling the client
- Returning structured OrderResult objects
- Logging all outcomes
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, Optional

from .client import BinanceFuturesClient, BinanceAPIError, BinanceNetworkError
from .logging_config import get_logger

logger = get_logger("bot.orders")


@dataclass
class OrderResult:
    """Structured representation of a placed order response."""

    success: bool
    order_id: Optional[int] = None
    client_order_id: Optional[str] = None
    symbol: Optional[str] = None
    side: Optional[str] = None
    order_type: Optional[str] = None
    status: Optional[str] = None
    price: Optional[str] = None
    avg_price: Optional[str] = None
    orig_qty: Optional[str] = None
    executed_qty: Optional[str] = None
    time_in_force: Optional[str] = None
    error_message: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> "OrderResult":
        return cls(
            success=True,
            order_id=data.get("orderId"),
            client_order_id=data.get("clientOrderId"),
            symbol=data.get("symbol"),
            side=data.get("side"),
            order_type=data.get("type"),
            status=data.get("status"),
            price=data.get("price"),
            avg_price=data.get("avgPrice"),
            orig_qty=data.get("origQty"),
            executed_qty=data.get("executedQty"),
            time_in_force=data.get("timeInForce"),
            raw=data,
        )

    @classmethod
    def from_error(cls, message: str) -> "OrderResult":
        return cls(success=False, error_message=message)


def _fmt(value: Optional[Decimal]) -> Optional[str]:
    """Format a Decimal to string, stripping trailing zeros (e.g. 0.001 not 1E-3)."""
    if value is None:
        return None
    return f"{value:f}"


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: Decimal,
    price: Optional[Decimal] = None,
    stop_price: Optional[Decimal] = None,
    time_in_force: str = "GTC",
    reduce_only: bool = False,
) -> OrderResult:
    """
    Place an order using the provided client.

    Returns an OrderResult (never raises — all exceptions are captured).
    """
    try:
        response = client.place_order(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=_fmt(quantity),
            price=_fmt(price),
            stop_price=_fmt(stop_price),
            time_in_force=time_in_force,
            reduce_only=reduce_only,
        )
    except BinanceAPIError as exc:
        logger.error(
            "API error placing %s %s order on %s: [%s] %s",
            side,
            order_type,
            symbol,
            exc.code,
            exc.message,
        )
        return OrderResult.from_error(f"Binance API error [{exc.code}]: {exc.message}")

    except BinanceNetworkError as exc:
        logger.error("Network error placing order: %s", exc)
        return OrderResult.from_error(f"Network error: {exc}")

    except Exception as exc:
        logger.exception("Unexpected error placing order: %s", exc)
        return OrderResult.from_error(f"Unexpected error: {exc}")

    result = OrderResult.from_api_response(response)
    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
        result.order_id,
        result.status,
        result.executed_qty,
        result.avg_price,
    )
    return result


def print_result(result: OrderResult, verbose: bool = False) -> None:
    """Pretty-print the order result to stdout."""
    SEPARATOR = "─" * 54

    if result.success:
        print(f"\n✅  Order placed successfully")
        print(SEPARATOR)
        print(f"  Order ID      : {result.order_id}")
        print(f"  Symbol        : {result.symbol}")
        print(f"  Side          : {result.side}")
        print(f"  Type          : {result.order_type}")
        print(f"  Status        : {result.status}")
        print(f"  Orig Qty      : {result.orig_qty}")
        print(f"  Executed Qty  : {result.executed_qty}")
        avg = result.avg_price or result.price or "N/A"
        print(f"  Avg / Set Price: {avg}")
        if result.time_in_force:
            print(f"  Time-In-Force : {result.time_in_force}")
        if verbose:
            print(f"\n  Raw response  : {result.raw}")
        print(SEPARATOR)
    else:
        print(f"\n❌  Order failed")
        print(SEPARATOR)
        print(f"  Reason: {result.error_message}")
        print(SEPARATOR)
