"""Stage 4: an LSM-tree (DDIA ch. 3, "SSTables and LSM-Trees").

The design behind LevelDB, RocksDB and Cassandra's storage engine.

- Writes go to `wal.log` (the write-ahead log, kept only for crash recovery)
  and to `self.memtable`, an in-memory map.
- When the memtable holds `memtable_max_entries` keys, it is written out
  sorted by key as a new SSTable (sorted string table),
  `sstable-000001.sst`, `sstable-000002.sst`, ... and the WAL is emptied.
  A tombstone is written to the SSTable like any other record.
- Because an SSTable is sorted, it needs only a sparse index: the key and
  offset of every `sparse_index_every`-th record. To find a key, start at
  the last sparse entry <= key and read forward until you pass it.
- A get checks the memtable, then the SSTables from newest to oldest, and
  stops at the first record for the key (a tombstone means "deleted").
- `compact()` merges all SSTables into one, newest record wins, and drops
  tombstones. `scan(start, end)` returns live keys in [start, end) in order,
  the operation a hash index cannot do.

A dict sorted at flush time is fine for the memtable here. Real engines use a
skip list or a balanced tree so the memtable is always sorted.

Questions to answer in your notes:
- Why do reads of a key that does not exist cost the most? How would a Bloom
  filter per SSTable help?
- Compare write amplification (bytes written to disk per byte the user wrote)
  between this store and Stage 3.
"""

from pathlib import Path

from kv_record import encode, iter_records, read_record  # noqa: F401


class LSMStore:
    WAL_NAME = "wal.log"

    def __init__(
        self,
        directory: str | Path,
        memtable_max_entries: int = 100,
        sparse_index_every: int = 16,
    ):
        """Load the sparse index of every sstable-*.sst, then replay wal.log into
        the memtable (truncating a torn tail), then open the WAL for appending."""
        self.memtable: dict[str, str | None] = {}  # None is a tombstone
        self.memtable_max_entries = memtable_max_entries
        self.sparse_index_every = sparse_index_every
        raise NotImplementedError("LSMStore.__init__")

    def put(self, key: str, value: str) -> None:
        """Append to the WAL, then update the memtable; flush() when it is full."""
        raise NotImplementedError("LSMStore.put")

    def delete(self, key: str) -> None:
        raise NotImplementedError("LSMStore.delete")

    def flush(self) -> None:
        """Write the memtable as a new sorted SSTable, then empty the memtable and the WAL.

        Write to a temporary name and rename it into place (os.replace), so a
        crash never leaves a half-written SSTable under a real name.
        """
        raise NotImplementedError("LSMStore.flush")

    def get(self, key: str) -> str | None:
        raise NotImplementedError("LSMStore.get")

    def scan(self, start: str, end: str) -> list[tuple[str, str]]:
        """Live (key, value) pairs with start <= key < end, sorted by key.

        First make it correct; then try heapq.merge over the SSTables so a scan
        streams instead of loading everything.
        """
        raise NotImplementedError("LSMStore.scan")

    def compact(self) -> None:
        raise NotImplementedError("LSMStore.compact")

    def close(self) -> None:
        raise NotImplementedError("LSMStore.close")
