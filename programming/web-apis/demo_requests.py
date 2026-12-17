"""Send example requests to orders_api.app and print each answer. The outputs in README.md come from this script.

FastAPI's TestClient calls the app inside this process, so no server is started. Run: python demo_requests.py
"""

import json

from fastapi.testclient import TestClient

import shop
from orders_api import API_KEY, app

client = TestClient(app, headers={"X-Api-Key": API_KEY})  # sent with every request unless a request overrides it


def show(label: str, method: str, path: str, **request_options) -> None:
    response = client.request(method, path, **request_options)
    print(label)
    print(f"  {method} {path}")
    if "json" in request_options:
        print(f"  body: {json.dumps(request_options['json'])}")
    print(f"  -> {response.status_code} {response.text}")
    print()


shop.reset()
show("1. Shipped orders since 2026-12-01 (query parameters)", "GET", "/api/orders?status=shipped&since=2026-12-01")
show("2. One order (path parameter)", "GET", "/api/orders/1002")
show("3. An order that does not exist", "GET", "/api/orders/9999")
show("4. A path parameter of the wrong type", "GET", "/api/orders/abc")
show("5. A query parameter of the wrong type", "GET", "/api/orders?since=yesterday")
show(
    "6. Start a refund (POST with a body)",
    "POST",
    "/api/orders/1002/refund",
    json={"amount": 20.0, "reason": "damaged box"},
)
show(
    "7. The same refund again",
    "POST",
    "/api/orders/1002/refund",
    json={"amount": 20.0, "reason": "damaged box"},
)
show("8. A refund larger than the order", "POST", "/api/orders/1001/refund", json={"amount": 500.0})
show("9. A body without a required field", "POST", "/api/orders/1001/refund", json={"reason": "late"})
show(
    "10. A misspelt optional field",
    "POST",
    "/api/orders/1001/refund",
    json={"amount": 10.0, "reson": "late"},
)
show(
    "11. Change the address (PUT)",
    "PUT",
    "/api/orders/1003/shipping-address",
    json={"address": "1 Main St, Lakeside", "expected": "9 Pine Rd, Lakeside"},
)
show(
    "12. A second client that still shows the old address",
    "PUT",
    "/api/orders/1003/shipping-address",
    json={"address": "2 Bay Rd, Lakeside", "expected": "9 Pine Rd, Lakeside"},
)
show("13. A wrong API key (the middleware answers)", "GET", "/api/orders", headers={"X-Api-Key": "wrong"})
