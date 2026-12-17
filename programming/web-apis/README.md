# Web APIs with FastAPI

A web API is a set of URLs that a program answers. A browser page, a mobile app or another service sends a request to one of the URLs; the server runs the function that belongs to it and sends back data, usually JSON. These notes explain the basics (methods, paths, parameters, bodies, status codes) and how FastAPI, a Python web framework, maps them onto Python functions.

One toy API runs through the notes: the orders of an online shop. A client can list orders, look one up, start a refund and change the shipping address. Every output shown here was produced by `demo_requests.py`.

**Files in this folder**

| File | Contents |
| --- | --- |
| `README.md` | These notes |
| `shop.py` | The orders and the rules for changing them. Knows nothing about HTTP |
| `orders_api.py` | The HTTP side: which function answers which method and path, and which status code each exception becomes |
| `demo_requests.py` | Sends 13 example requests to the app, without starting a server, and prints each answer |
| `requirements.txt` | FastAPI, and the HTTP client its `TestClient` needs |

Setup, from the repo root (Python 3.11 or newer):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r programming/web-apis/requirements.txt
cd programming/web-apis
python demo_requests.py
```

## Prerequisites

Python functions, dicts and exceptions. [Context managers](../python/context-managers/) for Section 5. Type hints such as `int | None` are read by FastAPI, so it helps to know the syntax.

## Contents

1. [A request and its answer](#1-a-request-and-its-answer)
2. [Routes, routers and decorators](#2-routes-routers-and-decorators)
3. [Where a route's inputs come from](#3-where-a-routes-inputs-come-from)
4. [Pydantic models: the shape of a body](#4-pydantic-models-the-shape-of-a-body)
5. [Errors: HTTPException, and one place to map them](#5-errors-httpexception-and-one-place-to-map-them)
6. [Two clients at once: optimistic concurrency](#6-two-clients-at-once-optimistic-concurrency)
7. [Middleware: code that runs before every route](#7-middleware-code-that-runs-before-every-route)
8. [`def` or `async def`](#8-def-or-async-def)
9. [Static files and caching](#9-static-files-and-caching)
10. [Watching requests in the browser](#10-watching-requests-in-the-browser)
11. [Exercises](#11-exercises)
12. [Further reading](#12-further-reading)

## 1. A request and its answer

A request has four parts:

- a **method**: what kind of action (GET, POST, PUT, ...);
- a **path**: which thing, e.g. `/api/orders/1002`;
- **query parameters** (optional): options after a `?`, e.g. `?status=shipped&since=2026-12-01`;
- a **body** (optional): JSON data, sent with POST and PUT.

The answer has a **status code** (a number that says how it went), headers, and a body.

**Methods** (defined in RFC 9110, the HTTP standard):

- **GET** reads something. It is *safe*: it changes nothing on the server, so a browser, a proxy or a retry may repeat it freely. No body.
- **POST** does something, or creates something; the server decides what. It is neither safe nor idempotent: sending it twice may do it twice. Example 7 below shows how the toy API refuses a second refund.
- **PUT** replaces the thing at this path with the body. It is *idempotent*: sending the same PUT twice leaves the server in the same state as sending it once. The two answers may differ; the state may not.
- **DELETE** removes the thing at this path. Idempotent too. Not in the toy.
- **PATCH** changes part of the thing. Not in the toy.

**Status codes** used here:

| Code | Meaning | Examples below |
| --- | --- | --- |
| 200 OK | worked | 1, 2, 11 |
| 202 Accepted | started; finishes later | 6 |
| 400 Bad Request | the request breaks a rule of the app | 8 |
| 401 Unauthorized | not logged in (despite the name) | 13 |
| 403 Forbidden | logged in, but not allowed | Section 5 |
| 404 Not Found | no such thing | 3 |
| 409 Conflict | the thing's current state does not allow it | 7, 12 |
| 422 Unprocessable Content | wrong types or fields; FastAPI sends it by itself | 4, 5, 9, 10 |
| 500 Internal Server Error | the server failed | Section 5 |

Rule of thumb: 2xx worked; 4xx the request is wrong, and sending it again unchanged will not help (a 409 may, after reading the thing again); 5xx the server failed.

## 2. Routes, routers and decorators

A **route** links one method and one path to one Python function. From `orders_api.py`:

```python
router = APIRouter(prefix="/api/orders")


@router.get("")
def list_orders(status: str | None = None, since: datetime.date | None = None) -> dict[str, Any]:
    return {"orders": shop.list_orders(status, since)}

...

app = FastAPI(title="Toy shop API")
app.include_router(router)
```

- **`APIRouter`** is a group of routes. Every path in the group starts with its prefix, `/api/orders`. `app.include_router(router)` adds the group to the app. A large app keeps one router per area in its own file.
- **`@router.get("")` is a decorator**: a line starting with `@` above a `def`. Python passes the function below to it, so the lines are shorthand for:
  ```python
  def list_orders(...): ...
  list_orders = router.get("")(list_orders)
  ```
  `router.get("")` records `list_orders` as the answer to GET on the prefix plus `""`, that is `GET /api/orders`, and hands the function back unchanged.
- **The return value becomes the JSON body.** A dict becomes a JSON object; a `datetime.date` becomes a string such as `"2026-12-01"` (see `ordered_on` in example 1). The status is 200 unless the decorator says otherwise: `@router.post("/{order_id}/refund", status_code=202)`.

## 3. Where a route's inputs come from

FastAPI reads the function's parameters and their type hints, and decides where each value comes from:

- **A name in `{}` in the path is a path parameter.** `@router.get("/{order_id}")` with `def get_order(order_id: int)`: for `/api/orders/1002`, `order_id` is the integer `1002`.
- **A plain type that is not in the path is a query parameter.** `status: str | None = None` and `since: datetime.date | None = None` in `list_orders`. A parameter without a default is required.
- **A pydantic model is the JSON body** (Section 4).
- **`request: Request`** gives the raw request, for anything FastAPI does not read for you (a header, the client's address).

FastAPI converts each value to its type before calling the function, and answers 422 when it cannot; the function never runs. The `loc` field of a 422 says where the bad value was.

```
1. Shipped orders since 2026-12-01 (query parameters)
  GET /api/orders?status=shipped&since=2026-12-01
  -> 200 {"orders":[{"order_id":1001,"customer":"Ana","status":"shipped","ordered_on":"2026-12-01","total":59.9,"shipping_address":"12 Oak St, Springfield","refund":null},{"order_id":1002,"customer":"Ben","status":"shipped","ordered_on":"2026-12-03","total":120.0,"shipping_address":"4 Elm Ave, Riverton","refund":null}]}

2. One order (path parameter)
  GET /api/orders/1002
  -> 200 {"order_id":1002,"customer":"Ben","status":"shipped","ordered_on":"2026-12-03","total":120.0,"shipping_address":"4 Elm Ave, Riverton","refund":null}

3. An order that does not exist
  GET /api/orders/9999
  -> 404 {"detail":"No order 9999"}

4. A path parameter of the wrong type
  GET /api/orders/abc
  -> 422 {"detail":[{"type":"int_parsing","loc":["path","order_id"],"msg":"Input should be a valid integer, unable to parse string as an integer","input":"abc"}]}

5. A query parameter of the wrong type
  GET /api/orders?since=yesterday
  -> 422 {"detail":[{"type":"date_from_datetime_parsing","loc":["query","since"],"msg":"Input should be a valid date or datetime, input is too short","input":"yesterday","ctx":{"error":"input is too short"}}]}
```

Which to use: the path says **which thing** (`/api/orders/1002`); query parameters say **how to read** it (filters, date ranges, page numbers); the body carries **the data to save or act on**.

## 4. Pydantic models: the shape of a body

A body is described by a class based on pydantic's `BaseModel`:

```python
class RefundRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: float
    reason: str = ""


@router.post("/{order_id}/refund", status_code=202)
def start_refund(order_id: int, body: RefundRequest) -> dict[str, Any]:
    with http_errors():
        refund = shop.start_refund(order_id, body.amount, body.reason)
    return {"refund": refund}
```

A field without a default (`amount`) is required; one with a default (`reason`) is optional. FastAPI checks the JSON against the class and answers 422 for a missing field or a wrong type.

```
6. Start a refund (POST with a body)
  POST /api/orders/1002/refund
  body: {"amount": 20.0, "reason": "damaged box"}
  -> 202 {"refund":{"amount":20.0,"reason":"damaged box","status":"pending"}}

9. A body without a required field
  POST /api/orders/1001/refund
  body: {"reason": "late"}
  -> 422 {"detail":[{"type":"missing","loc":["body","amount"],"msg":"Field required","input":{"reason":"late"}}]}

10. A misspelt optional field
  POST /api/orders/1001/refund
  body: {"amount": 10.0, "reson": "late"}
  -> 422 {"detail":[{"type":"extra_forbidden","loc":["body","reson"],"msg":"Extra inputs are not permitted","input":"late"}]}
```

**`extra="forbid"`** rejects any field the class does not list. It matters for optional fields. Without it, pydantic drops unknown fields without a word: the same request as example 10 against a model without `extra="forbid"` gave `202 {"amount":10.0,"reason":""}`, a refund recorded without its reason (checked with a separate model; not part of the demo). A misspelt *required* field is a 422 either way, because the required field is then missing.

## 5. Errors: HTTPException, and one place to map them

`raise HTTPException(status_code=404, detail="No order 9999")` stops the route; FastAPI answers with that status and the body `{"detail": "No order 9999"}`. A page shows the `detail` to the user.

The toy keeps HTTP out of the business code. `shop.py` raises its own exceptions (`OrderNotFound`, `BadRequest`, `Conflict`), and `orders_api.py` maps them to status codes in one place, a [context manager](../python/context-managers/) that every route uses:

```python
@contextlib.contextmanager
def http_errors() -> Iterator[None]:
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
```

```
7. The same refund again
  POST /api/orders/1002/refund
  body: {"amount": 20.0, "reason": "damaged box"}
  -> 409 {"detail":"Order 1002 already has a refund (pending)"}

8. A refund larger than the order
  POST /api/orders/1001/refund
  body: {"amount": 500.0}
  -> 400 {"detail":"The refund must be above 0 and at most the order total (59.90)"}
```

Why the split: `shop.py` can be reused by a command-line tool or a nightly job that knows nothing about HTTP, and the API file stays a thin layer of translation.

Points to watch:

- **Keep only the business call inside `with http_errors():`.** An `HTTPException` raised inside the block is an `Exception` too, so the last branch turns it into a 500. Checked: a route that raised `HTTPException(403, "not yours")` inside the block answered `500 {"detail":"HTTPException: 403: not yours"}`.
- **`logger.exception(...)`** writes the exception and its traceback (the chain of calls that led to it) to the server's log; the client gets only the message.
- **Sending the error text to the client** helps on an internal tool, where the users are the developers. A public API should send a generic message instead, since error text can reveal internals (table names, file paths).

## 6. Two clients at once: optimistic concurrency

Two support agents open order 1003 at the same time and both edit the shipping address. Without care, the second save silently overwrites the first. The toy asks the client to send, with the new address, the address it last read (`expected`). The server refuses the save when the stored address is no longer that one:

```python
class AddressChange(BaseModel):
    address: str
    expected: str
```

```
11. Change the address (PUT)
  PUT /api/orders/1003/shipping-address
  body: {"address": "1 Main St, Lakeside", "expected": "9 Pine Rd, Lakeside"}
  -> 200 {"shipping_address":"1 Main St, Lakeside"}

12. A second client that still shows the old address
  PUT /api/orders/1003/shipping-address
  body: {"address": "2 Bay Rd, Lakeside", "expected": "9 Pine Rd, Lakeside"}
  -> 409 {"detail":"The address changed since you read it; it is now '1 Main St, Lakeside'"}
```

This is **optimistic concurrency control**: assume conflicts are rare, do not lock anything, and detect a conflict when saving. The client that gets the 409 reads the order again and decides.

HTTP has a standard form of the same idea: the server sends an `ETag` header (a version tag of the thing) with each GET, the client sends it back in an `If-Match` header with its PUT, and the server answers `412 Precondition Failed` when the tag no longer matches (RFC 9110, sections 8.8.3 and 13.1.1). The toy uses a body field and 409 because it is easier to read; exercise 5 asks for the standard form.

## 7. Middleware: code that runs before every route

```python
@app.middleware("http")
async def require_api_key(request: Request, call_next):
    if request.headers.get("x-api-key") != API_KEY:
        return JSONResponse({"detail": "Not authenticated"}, status_code=401)
    return await call_next(request)
```

```
13. A wrong API key (the middleware answers)
  GET /api/orders
  -> 401 {"detail":"Not authenticated"}
```

Middleware receives every request before routing. It either answers by itself (here: 401) or passes the request on with `call_next` and gets the route's answer back, which it may change (add headers, compress). Login checks, security headers, request logging and compression are typical middleware. Because every request passes through `require_api_key`, no route needs to check the key itself.

The check covers every path, including FastAPI's interactive documentation page `/docs`: checked with the demo's client, `/docs` answered 401 without the key and 200 with it. Exercise 4 is about that.

## 8. `def` or `async def`

FastAPI runs a route written as a plain `def` in a pool of worker threads, and a route written as `async def` directly on the event loop, the single loop that serves all requests (FastAPI docs, "Concurrency and async / await"). Checked with two extra routes that return the name of their thread: the `def` route answered `'AnyIO worker thread'`; the `async def` route ran on the event loop's own thread.

Which to use:

- **`def`** when the route calls something that blocks: a database driver, `requests`, `time.sleep`, a slow computation. The worker thread waits; other requests are served meanwhile.
- **`async def`** only when every slow call in it is awaited (`await client.get(...)` with an async library). A blocking call inside `async def` stops the event loop, and with it every other request, including streamed answers.

All routes in the toy are plain `def`. The middleware has to be `async def` (FastAPI's `@app.middleware` requires it); it does nothing that blocks, so that is safe.

## 9. Static files and caching

Not part of the toy app; the snippets below are not run by the demo.

An app can also serve a folder of plain files (HTML, JavaScript, generated data) by **mounting** it, which links a path prefix to a whole folder instead of to one function:

```python
from fastapi.staticfiles import StaticFiles

app.mount("/site/data", StaticFiles(directory="generated"), name="site-data")
app.mount("/site", StaticFiles(directory="site", html=True), name="site")
```

- `html=True` answers `/site/` with `site/index.html`.
- The more specific path is mounted first. The first mount whose prefix matches gets the request, so mounted the other way round, `/site/data/...` would be looked up in `site/`.

**Caching.** A browser keeps copies of files. The `Cache-Control` header tells it what it may do with them. `no-cache` means "keep a copy, but ask the server every time whether it changed"; the server answers `304 Not Modified` without a body when it has not, which is cheap. Use it for files that change without changing their name (data rebuilt every hour, a page updated by each deploy):

```python
class RevalidatedStaticFiles(StaticFiles):
    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response
```

## 10. Watching requests in the browser

Open the browser's developer tools (Cmd+Option+I on a Mac, F12 elsewhere), choose the **Network** tab, and use the web page. Each row is one request. Click a row to see the method, URL, status code, request headers, the body sent ("Payload") and the answer ("Response"). It is the fastest way to see which API call a page makes and what came back.

From a terminal, `curl -i` prints the status line and headers before the body. Against the toy app served on port 8000 (exercise 4):

```bash
curl -i -H "X-Api-Key: demo-key" http://127.0.0.1:8000/api/orders/1002
```

## 11. Exercises

1. Remove `model_config = ConfigDict(extra="forbid")` from `RefundRequest` and run the demo again. What does example 10 answer now, and why is that worse?
   *Answer:* 202 with `"reason": ""`; the misspelt field is dropped and the refund is recorded without its reason.
2. Add `DELETE /api/orders/{order_id}/refund` that cancels a pending refund: 404 for an unknown order, 409 when the order has no refund, 200 otherwise. What does a second DELETE answer, and is the route still idempotent?
3. Add a route that raises `HTTPException(status_code=403, ...)` inside `with http_errors():`. Confirm it answers 500, then fix the route so it answers 403.
4. Serve the app: `pip install uvicorn`, then `uvicorn orders_api:app --reload` in this folder, and open http://127.0.0.1:8000/docs. Why does it answer 401? Let `/docs` and `/openapi.json` through the middleware and try the routes from that page.
5. Replace the `expected` field with the standard form of Section 6: GET returns an `ETag` header (for example a hash of the address), PUT requires an `If-Match` header, and the server answers 412 when it does not match and 428 Precondition Required when it is missing.

## 12. Further reading

| Material | Why read it |
| --- | --- |
| [RFC 9110, HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110) | The standard: section 9 for methods (safe and idempotent), section 15 for status codes, section 13 for `If-Match` |
| [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/) | Path and query parameters, request bodies, handling errors, middleware, bigger applications (`APIRouter`), static files, testing |
| [FastAPI: Concurrency and async / await](https://fastapi.tiangolo.com/async/) | When a route should be `def` and when `async def` |
| [Pydantic: Models](https://docs.pydantic.dev/latest/concepts/models/) | Fields, defaults, validation, and what happens to extra data |
| [MDN: HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP) | Readable reference for methods, status codes, headers and caching |
| JJ Geewax, *API Design Patterns* (Manning, 2021) | Designing APIs beyond the basics: naming, pagination, long-running operations, safe retries. On the learning-goals list in the [main README](../../README.md) |
| [Context managers](../python/context-managers/) | The `with` pattern Section 5 relies on |
