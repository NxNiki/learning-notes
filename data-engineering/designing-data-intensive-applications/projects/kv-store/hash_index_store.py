"""Stage 2: the same log, plus an in-memory hash index (DDIA ch. 3, "Hash indexes").

This is the design of Bitcask, the storage engine of Riak. `self.index` maps
each live key to the byte offset of its latest record in `data.log`. A get
is one dictionary lookup, one seek and one read. The cost: every key must fit
in memory, and the index is lost on shutdown, so opening the store rebuilds
it by scanning the whole file.

Questions to answer in your notes:
- Why does a delete still have to write a tombstone, when it could just
  remove the key from the index?
- How long does opening take with 1 million keys? What would a "hint file"
  (Bitcask's saved copy of the index) change?
"""

from pathlib import Path

from kv_record import encode, iter_records, read_record  # noqa: F401


class HashIndexStore:
    FILE_NAME = "data.log"

    def __init__(self, directory: str | Path):
        """Open the log, rebuild `self.index` by scanning it, and truncate a torn tail.

        A tombstone removes its key from the index.
        """
        self.index: dict[str, int] = {}
        raise NotImplementedError("HashIndexStore.__init__")

    def put(self, key: str, value: str) -> None:
        """Append the record and point the index at its start offset.

        Track the end of the file yourself (or use os.path.getsize):
        tell() on a file opened in append mode is not reliable on every platform.
        """
        raise NotImplementedError("HashIndexStore.put")

    def delete(self, key: str) -> None:
        raise NotImplementedError("HashIndexStore.delete")

    def get(self, key: str) -> str | None:
        """Look up the offset, seek, and read_record there."""
        raise NotImplementedError("HashIndexStore.get")

    def close(self) -> None:
        raise NotImplementedError("HashIndexStore.close")
