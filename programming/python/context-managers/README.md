# Context managers and the `with` statement

A `with` block runs setup code before a block of code and cleanup code after it, and the cleanup runs even when the block raises an exception or returns early. Files, database connections, locks and web frameworks all rely on it, so it is worth knowing how it works underneath and how to write your own.

**Files in this folder**

| File | Contents |
| --- | --- |
| `README.md` | These notes |
| `context_managers_demo.py` | Every example below; the outputs shown here come from running it |

Run it from the repo root (standard library only):

```bash
python programming/python/context-managers/context_managers_demo.py
```

## Prerequisites

Functions, classes and exceptions (`try` / `except` / `finally`) in Python. Section 3 uses a generator function (a function containing `yield`); you only need to know that `yield` pauses the function and hands a value to the caller.

## 1. What `with` does

```python
with open("orders.csv") as f:
    text = f.read()
```

does the same as

```python
f = open("orders.csv")
try:
    text = f.read()
finally:
    f.close()       # runs whether read() worked or raised
```

For `with X as v: <block>`, Python takes four steps:

1. It calls `X.__enter__()` and puts the result in `v`.
2. It runs the block.
3. It always calls `X.__exit__(exc_type, exc, traceback)`: after the block ends normally (all three arguments are `None`), after it raises (the arguments describe the exception), and after a `return` or `break` inside the block.
4. If `__exit__` returns `True`, the exception stops there. Otherwise it continues to the caller.

The object after `with` is called a **context manager**: any object with `__enter__` and `__exit__`. A function is not special by itself: `with timer("x"):` first calls `timer("x")`, and what that call returns must be a context manager. `@contextlib.contextmanager` (Section 3) turns a function with one `yield` into a function that returns one.

## 2. Written as a class

```python
class Timer:
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        print(f"  enter {self.label}")
        self.start = time.perf_counter()
        return self                      # goes into the variable after `as`

    def __exit__(self, exc_type, exc, traceback):
        seconds = time.perf_counter() - self.start
        error_name = exc_type.__name__ if exc_type else None
        print(f"  exit {self.label}: {seconds:.1f} s, exception = {error_name}")
        return False                     # an exception raised in the block continues to the caller
```

```
A. Class, the block ends normally
  enter A
  block runs; the variable after `as` is a Timer
  exit A: 0.1 s, exception = None

B. Class, the block raises
  enter B
  block runs, then raises
  exit B: 0.0 s, exception = ValueError
  caught outside the with: bad value
```

In B, `exit B` is printed before the exception reaches the `except` outside the `with`: the cleanup runs first, then the exception continues.

## 3. The same thing with `@contextmanager`

Writing a class with two methods is verbose. `contextlib.contextmanager` builds the context manager from a generator function:

```python
@contextlib.contextmanager
def timer(label):
    print(f"  enter {label}")            # before yield: __enter__
    start = time.perf_counter()
    try:
        yield start                      # the with block runs here; `start` goes into the `as` variable
    finally:
        print(f"  exit {label}: {time.perf_counter() - start:.1f} s")   # after yield: __exit__
```

- The code before `yield` is `__enter__`.
- The value after `yield` goes into the variable after `as`.
- The code after `yield` is `__exit__`.
- An exception raised in the `with` block is raised again at the `yield` line, inside the function, so a `try` around the `yield` can catch it.

```
C. @contextmanager with try/finally, the block raises
  enter C
  block runs, then raises
  exit C: 0.0 s
  caught outside the with: bad value
```

The function must contain exactly one `yield`, and that `yield` must run exactly once.

## 4. The usual mistake: no `try` / `finally` around `yield`

```python
@contextlib.contextmanager
def timer_without_finally(label):
    print(f"  enter {label}")
    start = time.perf_counter()
    yield start
    print(f"  exit {label}: {time.perf_counter() - start:.1f} s")    # skipped when the block raises
```

```
D. @contextmanager without try/finally, the block raises
  enter D
  block runs, then raises
  caught outside the with: bad value <- no 'exit D' line was printed
```

The exception came out at the `yield` and left the function, so the line after `yield` never ran. With a real cleanup, such as closing a connection, the connection would stay open.

## 5. Turning one exception into another

A web API turns the exceptions of its business code into HTTP status codes: an unknown order is a 404, anything unexpected a 500. One context manager can do that for every route:

```python
@contextlib.contextmanager
def http_errors():
    try:
        yield
    except OrderNotFound as exc:
        raise HttpError(f"404 {exc}")
    except Exception as exc:
        raise HttpError(f"500 {type(exc).__name__}: {exc}")


def get_order_route(order_id):
    with http_errors():
        return get_order(order_id)       # raises OrderNotFound for an unknown id
```

```
E. Turning exceptions into HTTP errors
  get_order_route(1001) -> {'order_id': 1001, 'total': 59.9}
  get_order_route(9999) -> HttpError: 404 No order 9999
  get_order_route([1001]) -> HttpError: 500 TypeError: unhashable type: 'list'
```

Why a `with` block and not a helper function: each route wraps a different piece of code, and a `with` block wraps it where it stands. A `return` inside the block still works. Without it, every route would repeat the same `except` branches. [Web APIs with FastAPI](../../web-apis/), Section 5, uses this pattern in a real FastAPI app.

## 6. A database connection: saved only when the block succeeds

```python
@contextlib.contextmanager
def open_database(path):
    connection = sqlite3.connect(path)
    try:
        connection.execute("create table if not exists orders (order_id integer primary key, total real)")
        yield connection
        connection.commit()      # after yield but outside finally: runs only when the block raised nothing
    finally:
        connection.close()       # runs always
```

```
F. A database connection: commit only on success
  after a block that succeeded: 1 order(s) saved
  a block that raised: payment service down
  after the block that raised: 1 order(s) saved
```

The second block inserted order 1002 and then raised. `commit()` was skipped and `close()` ran, so the insert was discarded: the table still holds one order. Where a line sits relative to `yield` and `finally` decides when it runs:

- before `yield`: on entering the block;
- after `yield`, inside `try` but outside `finally`: only when the block succeeded;
- in `finally`: always.

The demo also uses `tempfile.TemporaryDirectory()`, another context manager: the folder and the database file in it are deleted when its block ends.

## 7. `sqlite3`'s own connection: commits, but does not close

`sqlite3.Connection` is itself a context manager, but not the one you might expect:

```python
connection = sqlite3.connect(":memory:")
with connection:
    connection.execute("create table orders (order_id integer)")
```

```
G. sqlite3's own connection as a context manager: commits, but does not close
  after the with block, the connection still answers: (1,)
```

Its `__exit__` commits when the block succeeds and rolls back when it raises, but leaves the connection open (Python docs, `sqlite3`, "How to use the connection context manager"). That is why Section 6 writes its own `open_database`. Read what a library's `__exit__` does before relying on it.

## 8. A bug pattern: a function pasted into a `@contextmanager` function

This happened in a real code base. A new helper function was pasted after the first line of a `@contextmanager` function:

```python
@contextlib.contextmanager
def open_database_broken(path):
    connection = sqlite3.connect(path)
def add_missing_columns(connection):          # pasted here by mistake
    connection.execute("alter table orders add column currency text")

    try:
        yield connection
        connection.commit()
    finally:
        connection.close()
```

```
H. A function pasted into a @contextmanager function
  TypeError: 'NoneType' object is not an iterator
```

Why that error:

1. The `def` at column 0 ends `open_database_broken` after its first line. The indented lines below it, the `yield` included, become the body of `add_missing_columns`.
2. `open_database_broken` has no `yield` left, so it is an ordinary function, and calling it returns `None`.
3. `@contextmanager` calls `next()` on what the function returns, to run it up to its `yield`. `next(None)` raises the `TypeError`.

Every `with open_database_broken(...)` fails, so every caller breaks at once. A linter flags the pasted line (pycodestyle / ruff `E302`: two blank lines expected before a top-level `def`), and any test that opens the database fails.

## 9. Context managers you will meet

- `open(...)`: closes the file.
- `threading.Lock()`: `with lock:` acquires the lock and always releases it.
- `sqlite3.Connection`: commits or rolls back, without closing (Section 7).
- `tempfile.TemporaryDirectory()`: deletes the folder.
- `contextlib.suppress(FileNotFoundError)`: ignores that one exception inside the block.
- `contextlib.chdir(path)` (Python 3.11+): changes the working directory and changes it back.
- `unittest.mock.patch(...)`: replaces an object during a test and puts it back.
- `contextlib.ExitStack()`: enters a number of context managers known only at run time, and exits them all.
- `async with` and `@contextlib.asynccontextmanager`: the same idea for `async` code (`__aenter__` / `__aexit__`). FastAPI's `lifespan` (start-up and shut-down code of an app) is written this way.

## Exercises

1. Make `Timer.__exit__` return `True` and run example B again. What changes, and why is that rarely what you want?
   *Answer:* `exit B` still prints, but "caught outside the with" does not: `__exit__` returned `True`, so the `ValueError` stopped there. The caller never learns the block failed.
2. Write `@contextmanager def working_directory(path)` that changes into `path` and always changes back. Compare it with `contextlib.chdir`.
3. Rewrite `open_database` (Section 6) as a class with `__enter__` and `__exit__`. Hint: `__exit__` gets `exc_type`; commit only when it is `None`.
4. In example F, why does the table hold one order and not two after the second block? Which single line would you move to save order 1002 even when the block raises, and why would that be a bad idea?

## Further reading

| Material | Why read it |
| --- | --- |
| [PEP 343: The "with" Statement](https://peps.python.org/pep-0343/) | Why `with` was added, and the exact steps Python runs for it |
| [Python docs: `contextlib`](https://docs.python.org/3/library/contextlib.html) | `contextmanager`, `suppress`, `chdir`, `ExitStack`, `asynccontextmanager` |
| [Python docs: the `with` statement](https://docs.python.org/3/reference/compound_stmts.html#the-with-statement) | The language reference, including several context managers in one `with` |
| [Python docs: `sqlite3`](https://docs.python.org/3/library/sqlite3.html), section "How to use the connection context manager" | What `with connection:` does and does not do |
| [Web APIs with FastAPI](../../web-apis/) | Section 5 uses a context manager to turn exceptions into HTTP status codes |
