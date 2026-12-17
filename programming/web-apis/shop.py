"""An online shop's orders and the rules for changing them.

Nothing in this file knows about HTTP. orders_api.py turns requests into calls of these functions, and the
exceptions below into status codes.
"""

import copy
import datetime


class OrderNotFound(Exception):
    """No order has this id."""


class BadRequest(Exception):
    """The request itself is wrong, e.g. a refund larger than the order."""


class Conflict(Exception):
    """The request is well formed, but the order's current state does not allow it."""


SAMPLE_ORDERS = {
    1001: {
        "order_id": 1001,
        "customer": "Ana",
        "status": "shipped",
        "ordered_on": datetime.date(2026, 12, 1),
        "total": 59.90,
        "shipping_address": "12 Oak St, Springfield",
        "refund": None,
    },
    1002: {
        "order_id": 1002,
        "customer": "Ben",
        "status": "shipped",
        "ordered_on": datetime.date(2026, 12, 3),
        "total": 120.00,
        "shipping_address": "4 Elm Ave, Riverton",
        "refund": None,
    },
    1003: {
        "order_id": 1003,
        "customer": "Chen",
        "status": "processing",
        "ordered_on": datetime.date(2026, 12, 10),
        "total": 15.50,
        "shipping_address": "9 Pine Rd, Lakeside",
        "refund": None,
    },
}

orders: dict[int, dict] = {}


def reset() -> None:
    """Start again from the sample orders."""
    orders.clear()
    orders.update(copy.deepcopy(SAMPLE_ORDERS))


def list_orders(status: str | None, since: datetime.date | None) -> list[dict]:
    """The orders with this status (None: any), ordered on or after `since` (None: any day)."""
    return [
        order
        for order in orders.values()
        if (status is None or order["status"] == status) and (since is None or order["ordered_on"] >= since)
    ]


def get_order(order_id: int) -> dict:
    if order_id not in orders:
        raise OrderNotFound(f"No order {order_id}")
    return orders[order_id]


def start_refund(order_id: int, amount: float, reason: str) -> dict:
    """Record a refund as pending. In a real shop a payment provider pays it out later."""
    order = get_order(order_id)
    if not 0 < amount <= order["total"]:
        raise BadRequest(f"The refund must be above 0 and at most the order total ({order['total']:.2f})")
    if order["refund"] is not None:
        raise Conflict(f"Order {order_id} already has a refund ({order['refund']['status']})")
    order["refund"] = {"amount": amount, "reason": reason, "status": "pending"}
    return order["refund"]


def change_shipping_address(order_id: int, new_address: str, expected_address: str) -> str:
    """Replace the address, but only if it is still `expected_address`, the address the client last read.
    Otherwise someone else changed it in between, and their change is kept (Conflict)."""
    order = get_order(order_id)
    if order["shipping_address"] != expected_address:
        raise Conflict(f"The address changed since you read it; it is now {order['shipping_address']!r}")
    order["shipping_address"] = new_address
    return new_address


reset()
