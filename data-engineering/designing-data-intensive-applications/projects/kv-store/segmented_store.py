"""Stage 3: segments and compaction (DDIA ch. 3, "Hash indexes", compaction and merging).

With one file, the log grows without limit. Here, writes go to the active
segment, `segment-000001.log`, `segment-000002.log`, ... When the active
segment reaches `segment_max_bytes`, it is closed and a new one starts.
Closed segments never change.

`compact()` merges every closed segment into one, keeping only the latest
record for each key and dropping keys whose latest record is a tombstone.
The active segment is left alone. The index maps key -> (segment id, offset).

Questions to answer in your notes:
- Why is it safe to drop tombstones when every closed segment is merged, but
  not when only some of them are?
- compact() writes the merged file under a temporary name, renames it over
  the newest closed segment, then deletes the older ones. What does a reader
  see if the process crashes between the rename and the deletes? Can a
  deleted key come back?
"""

from pathlib import Path

from kv_record import encode, iter_records, read_record  # noqa: F401


class SegmentedStore:
    def __init__(self, directory: str | Path, segment_max_bytes: int = 4096):
        """Open every segment-*.log in id order, rebuild the index, and truncate
        a torn tail. The highest id is the active segment (start at 1 if none)."""
        self.index: dict[str, tuple[int, int]] = {}
        self.segment_max_bytes = segment_max_bytes
        raise NotImplementedError("SegmentedStore.__init__")

    def put(self, key: str, value: str) -> None:
        """Roll to a new segment first if the active one is full, then append."""
        raise NotImplementedError("SegmentedStore.put")

    def delete(self, key: str) -> None:
        raise NotImplementedError("SegmentedStore.delete")

    def get(self, key: str) -> str | None:
        raise NotImplementedError("SegmentedStore.get")

    def compact(self) -> None:
        """Merge all closed segments into one and update the index to the new offsets."""
        raise NotImplementedError("SegmentedStore.compact")

    def close(self) -> None:
        raise NotImplementedError("SegmentedStore.close")
