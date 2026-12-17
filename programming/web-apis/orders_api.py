"""HTTP side of the shop: which function answers which method and path.

GET  /api/orders?status=&since=                 the orders, optionally filtered by status and order date
GET  /api/orders/{order_id}                     one order
POST /api/orders/{order_id}/refund              start a refund: 202, or 409 when the order already has one
PUT  /api/orders/{order_id}/shipping-address    replace the address: 409 when it changed since the client read it

Every request needs the header X-Api-Key (require_api_key below). demo_requests.py sends examples of each.
"""

import contextlib
import datetime
import logging
from collections.abc import Iterator
from typing import Any

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

import shop

logger = logging.getLogger(__name__)

API_KEY = "demo-key"  # a real app reads secrets from its environment, never from the code

router = APIRouter(prefix="/api/orders")


@contextlib.contextmanager
def http_errors() -> Iterator[None]:
    """The shop's exceptions as HTTP answers. Anything unexpected is logged and becomes a 500."""
    try:
        yield
    except shop.OrderNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except shop.BadRequest as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except shop.Conflict as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except Exception as exc:
        logger.exception("request failed")
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}")


@router.get("")
def list_orders(status: str | None = None, since: datetime.date | None = None) -> dict[str, Any]:
    return {"orders": shop.list_orders(status, since)}


@router.get("/{order_id}")
def get_order(order_id: int) -> dict[str, Any]:
    with http_errors():
        return shop.get_order(order_id)


class RefundRequest(BaseModel):
    """`amount` is required, `reason` is optional. extra="forbid": a field the model does not list, e.g. a
    misspelt `reson`, is a 422; without it, pydantic would drop that field and record the refund without a
    reason."""

    model_config = ConfigDict(extra="forbid")

    amount: float
    reason: str = ""


@router.post("/{order_id}/refund", status_code=202)
def start_refund(order_id: int, body: RefundRequest) -> dict[str, Any]:
    """202 Accepted: the refund is recorded; the payment provider pays it out later."""
    with http_errors():
        refund = shop.start_refund(order_id, body.amount, body.reason)
    return {"refund": refund}


class AddressChange(BaseModel):
    """`address`: the new address. `expected`: the address as the client last read it, so that a change made by
    someone else in between is refused (409) instead of overwritten."""

    address: str
    expected: str


@router.put("/{order_id}/shipping-address")
def change_shipping_address(order_id: int, body: AddressChange) -> dict[str, Any]:
    with http_errors():
        address = shop.change_shipping_address(order_id, body.address, body.expected)
    return {"shipping_address": address}


app = FastAPI(title="Toy shop API")
app.include_router(router)


@app.middleware("http")
async def require_api_key(request: Request, call_next):
    """Runs before every route: a request without the right X-Api-Key header gets 401 and never reaches a route."""
    if request.headers.get("x-api-key") != API_KEY:
        return JSONResponse({"detail": "Not authenticated"}, status_code=401)
    return await call_next(request)
