"""Stage 1: an append-only log with no index (DDIA ch. 3, "the world's simplest database").

Every put and delete appends one record to `data.log`. Nothing is ever
changed in place. A get reads the whole file and keeps the last record it
sees for the key, so writes are fast and reads get slower as the file grows.

Build it, then measure it: time 10,000 puts and 1,000 gets. Stage 2 fixes
the slow reads.
"""

from pathlib import Path

from kv_record import encode, iter_records  # noqa: F401  (you will need these)


class LogStore:
    FILE_NAME = "data.log"

    def __init__(self, directory: str | Path):
        """Open (or create) the log in `directory`.

        If the last record is torn (a crash cut it short), truncate the file to
        the end of the last good record before appending. Otherwise the next
        record is written after the broken bytes, and every later scan stops
        at them. Hint: `iter_records` yields each record's end offset.
        """
        raise NotImplementedError("LogStore.__init__")

    def put(self, key: str, value: str) -> None:
        """Append a record. Call flush() so a reader opened afterwards sees it."""
        raise NotImplementedError("LogStore.put")

    def delete(self, key: str) -> None:
        """Append a tombstone: encode(key, None)."""
        raise NotImplementedError("LogStore.delete")

    def get(self, key: str) -> str | None:
        """Scan the whole file; the last record for the key wins. None if absent or deleted."""
        raise NotImplementedError("LogStore.get")

    def close(self) -> None:
        raise NotImplementedError("LogStore.close")
