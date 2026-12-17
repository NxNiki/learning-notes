"""Examples for README.md: each section prints what it does, and the outputs in README.md come from this script.

Run: python context_managers_demo.py (standard library only).
"""

import contextlib
import os
import sqlite3
import tempfile
import time


# Section 2. A context manager written as a class: `with` calls __enter__ and __exit__.
class Timer:
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        print(f"  enter {self.label}")
        self.start = time.perf_counter()
        return self  # goes into the variable after `as`

    def __exit__(self, exc_type, exc, traceback):
        seconds = time.perf_counter() - self.start
        error_name = exc_type.__name__ if exc_type else None
        print(f"  exit {self.label}: {seconds:.1f} s, exception = {error_name}")
        return False  # False: an exception raised in the block continues to the caller


# Section 3. The same timer as a generator function with @contextmanager.
@contextlib.contextmanager
def timer(label):
    print(f"  enter {label}")  # before yield: __enter__
    start = time.perf_counter()
    try:
        yield start  # the with block runs here; `start` goes into the variable after `as`
    finally:
        print(f"  exit {label}: {time.perf_counter() - start:.1f} s")  # after yield: __exit__


# Section 4. Without try/finally, the code after yield is skipped when the block raises.
@contextlib.contextmanager
def timer_without_finally(label):
    print(f"  enter {label}")
    start = time.perf_counter()
    yield start
    print(f"  exit {label}: {time.perf_counter() - start:.1f} s")


# Section 5. Turning one kind of exception into another, as a web API does with status codes.
class OrderNotFound(Exception):
    pass


class HttpError(Exception):
    pass


@contextlib.contextmanager
def http_errors():
    try:
        yield
    except OrderNotFound as exc:
        raise HttpError(f"404 {exc}")
    except Exception as exc:
        raise HttpError(f"500 {type(exc).__name__}: {exc}")


ORDERS = {1001: {"order_id": 1001, "total": 59.90}}


def get_order(order_id):
    if order_id not in ORDERS:
        raise OrderNotFound(f"No order {order_id}")
    return ORDERS[order_id]


def get_order_route(order_id):
    with http_errors():
        return get_order(order_id)


# Section 6. A database connection: saved only when the block succeeds, always closed.
@contextlib.contextmanager
def open_database(path):
    connection = sqlite3.connect(path)
    try:
        connection.execute("create table if not exists orders (order_id integer primary key, total real)")
        yield connection
        connection.commit()  # after yield but outside finally: runs only when the block raised nothing
    finally:
        connection.close()  # runs always


def count_orders(path):
    with open_database(path) as connection:
        return connection.execute("select count(*) from orders").fetchone()[0]


print("A. Class, the block ends normally")
with Timer("A") as timer_object:
    print("  block runs; the variable after `as` is a", type(timer_object).__name__)
    time.sleep(0.1)

print()
print("B. Class, the block raises")
try:
    with Timer("B"):
        print("  block runs, then raises")
        raise ValueError("bad value")
except ValueError as exc:
    print("  caught outside the with:", exc)

print()
print("C. @contextmanager with try/finally, the block raises")
try:
    with timer("C"):
        print("  block runs, then raises")
        raise ValueError("bad value")
except ValueError as exc:
    print("  caught outside the with:", exc)

print()
print("D. @contextmanager without try/finally, the block raises")
try:
    with timer_without_finally("D"):
        print("  block runs, then raises")
        raise ValueError("bad value")
except ValueError as exc:
    print("  caught outside the with:", exc, "<- no 'exit D' line was printed")

print()
print("E. Turning exceptions into HTTP errors")
print("  get_order_route(1001) ->", get_order_route(1001))
for order_id in [9999, [1001]]:  # a list as a dict key raises TypeError: an unexpected error, so a 500
    try:
        get_order_route(order_id)
    except HttpError as exc:
        print(f"  get_order_route({order_id!r}) -> HttpError: {exc}")

print()
print("F. A database connection: commit only on success")
with tempfile.TemporaryDirectory() as folder:  # also a context manager: the folder is deleted at the end
    path = os.path.join(folder, "shop.db")
    with open_database(path) as connection:
        connection.execute("insert into orders values (1001, 59.90)")
    print("  after a block that succeeded:", count_orders(path), "order(s) saved")
    try:
        with open_database(path) as connection:
            connection.execute("insert into orders values (1002, 120.00)")
            raise RuntimeError("payment service down")
    except RuntimeError as exc:
        print("  a block that raised:", exc)
    print("  after the block that raised:", count_orders(path), "order(s) saved")

print()
print("G. sqlite3's own connection as a context manager: commits, but does not close")
connection = sqlite3.connect(":memory:")
with connection:
    connection.execute("create table orders (order_id integer)")
print("  after the with block, the connection still answers:", connection.execute("select 1").fetchone())
connection.close()


# Section 7. A helper function pasted in the wrong place. The `def` at column 0 ends open_database_broken
# after its first line, so the indented lines below it, the yield included, become the body of
# add_missing_columns. open_database_broken no longer contains a yield and returns None.
@contextlib.contextmanager
def open_database_broken(path):
    connection = sqlite3.connect(path)
def add_missing_columns(connection):  # noqa: E302 (the mistake this section shows)
    connection.execute("alter table orders add column currency text")

    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


print()
print("H. A function pasted into a @contextmanager function")
try:
    with open_database_broken(":memory:") as connection:
        print("  never printed")
except TypeError as exc:
    print("  TypeError:", exc)
