"""Tests for the four key-value stores (see README.md in this folder).

The first group is the contract every stage must meet. The later groups check
what is specific to one stage. A stage whose methods still raise
NotImplementedError is reported as skipped (see conftest.py).
"""

import io
import random

import pytest

from hash_index_store import HashIndexStore
from kv_record import encode, iter_records, read_record
from log_store import LogStore
from lsm_store import LSMStore
from segmented_store import SegmentedStore

# Small limits, so a few hundred writes already roll segments and flush memtables.
STORES = {
    "1-log": lambda d: LogStore(d),
    "2-hash-index": lambda d: HashIndexStore(d),
    "3-segmented": lambda d: SegmentedStore(d, segment_max_bytes=256),
    "4-lsm": lambda d: LSMStore(d, memtable_max_entries=8, sparse_index_every=4),
}


@pytest.fixture(params=list(STORES))
def open_store(request, tmp_path):
    """Return a function that opens the store under test on tmp_path.

    Opening happens inside the test, so a constructor that still raises
    NotImplementedError makes the test skip instead of error.
    """
    opened = []

    def _open():
        store = STORES[request.param](tmp_path)
        opened.append(store)
        return store

    yield _open
    for store in opened:
        try:
            store.close()
        except Exception:
            pass


def newest_log_file(directory):
    """The file a store appends to: data.log, the newest segment, or wal.log."""
    return sorted(directory.glob("*.log"))[-1]


# --- Record format (kv_record.py, complete) ---------------------------------

def test_record_round_trip():
    f = io.BytesIO(encode("k", "v") + encode("gone", None))
    first, second = [r for _, _, r in iter_records(f)]
    assert (first.key, first.value, first.is_tombstone) == ("k", "v", False)
    assert (second.key, second.value, second.is_tombstone) == ("gone", None, True)


def test_record_torn_tail_and_bad_checksum_stop_the_scan():
    good, torn = encode("a", "1"), encode("b", "2")[:-1]
    records = list(iter_records(io.BytesIO(good + torn)))
    assert [(s, e, r.key) for s, e, r in records] == [(0, len(good), "a")]

    damaged = bytearray(encode("c", "3"))
    damaged[-1] ^= 0xFF
    assert list(iter_records(io.BytesIO(bytes(damaged)))) == []


# --- Contract: every stage --------------------------------------------------

def test_put_get_overwrite_missing(open_store):
    s = open_store()
    assert s.get("missing") is None
    s.put("a", "1")
    s.put("b", "2")
    s.put("a", "3")
    assert (s.get("a"), s.get("b")) == ("3", "2")


def test_delete(open_store):
    s = open_store()
    s.put("a", "1")
    s.delete("a")
    s.delete("never-written")
    assert s.get("a") is None
    s.put("a", "again")
    assert s.get("a") == "again"


def test_unicode_and_empty_value(open_store):
    s = open_store()
    s.put("数据", "密集型")
    s.put("empty", "")
    assert s.get("数据") == "密集型"
    assert s.get("empty") == ""


def test_survives_close_and_reopen(open_store, tmp_path):
    s = open_store()
    s.put("a", "1")
    s.put("b", "2")
    s.delete("b")
    s.close()
    s = open_store()
    assert (s.get("a"), s.get("b")) == ("1", None)


def test_torn_write_is_dropped_and_file_is_repaired(open_store, tmp_path):
    """A crash in the middle of the last write (DDIA ch. 3, "partially written records")."""
    s = open_store()
    s.put("a", "1")
    s.put("b", "2")
    s.close()
    path = newest_log_file(tmp_path)
    path.write_bytes(path.read_bytes()[:-3])  # cut the record for "b" short

    s = open_store()
    assert (s.get("a"), s.get("b")) == ("1", None)
    # The store must truncate the torn bytes on open; otherwise "c" is written
    # after them and is lost on the next reopen.
    s.put("c", "3")
    s.close()
    s = open_store()
    assert (s.get("a"), s.get("c")) == ("1", "3")


def test_random_operations_match_a_dict(open_store):
    rng = random.Random(42)
    keys = [f"key{i:02d}" for i in range(30)]
    model = {}
    s = open_store()
    for step in range(600):
        key = rng.choice(keys)
        if rng.random() < 0.2:
            s.delete(key)
            model.pop(key, None)
        else:
            value = f"v{step}"
            s.put(key, value)
            model[key] = value
        if step % 150 == 149:
            if hasattr(s, "compact"):
                s.compact()
            s.close()
            s = open_store()
        if step % 50 == 0:
            for k in keys:
                assert s.get(k) == model.get(k), (step, k)
    for k in keys:
        assert s.get(k) == model.get(k), k


# --- Stage 2: hash index ----------------------------------------------------

def test_hash_index_points_at_the_latest_record(tmp_path):
    s = HashIndexStore(tmp_path)
    s.put("a", "1")
    s.put("b", "2")
    s.put("a", "3")
    s.delete("b")
    assert set(s.index) == {"a"}
    with open(tmp_path / "data.log", "rb") as f:
        f.seek(s.index["a"])
        assert read_record(f).value == "3"
    s.close()
    s = HashIndexStore(tmp_path)  # the index is rebuilt by scanning the file
    assert set(s.index) == {"a"}
    s.close()


# --- Stage 3: segments and compaction ---------------------------------------

def test_segments_roll_and_compaction_shrinks_them(tmp_path):
    s = SegmentedStore(tmp_path, segment_max_bytes=256)
    for i in range(200):
        s.put(f"key{i % 5}", f"value{i}")
    s.delete("key4")
    segments = sorted(tmp_path.glob("segment-*.log"))
    size_before = sum(p.stat().st_size for p in segments)
    assert len(segments) > 3

    s.compact()
    segments = sorted(tmp_path.glob("segment-*.log"))
    assert len(segments) <= 2  # one compacted segment + the active one
    assert sum(p.stat().st_size for p in segments) < size_before / 5
    expected = {f"key{k}": f"value{195 + k}" for k in range(4)} | {"key4": None}
    assert {k: s.get(k) for k in expected} == expected

    s.close()
    s = SegmentedStore(tmp_path, segment_max_bytes=256)
    assert {k: s.get(k) for k in expected} == expected
    s.close()


# --- Stage 4: LSM-tree ------------------------------------------------------

def sstable_keys(path):
    with open(path, "rb") as f:
        return [r.key for _, _, r in iter_records(f)]


def test_memtable_flushes_to_sorted_sstables(tmp_path):
    s = LSMStore(tmp_path, memtable_max_entries=4, sparse_index_every=2)
    for key in ["d", "b", "a", "c", "h", "f", "e", "g", "x"]:
        s.put(key, key.upper())
    sstables = sorted(tmp_path.glob("sstable-*.sst"))
    assert len(sstables) == 2
    for path in sstables:
        keys = sstable_keys(path)
        assert keys == sorted(keys)
    assert sstable_keys(sstables[0]) == ["a", "b", "c", "d"]
    with open(tmp_path / "wal.log", "rb") as f:
        assert [r.key for _, _, r in iter_records(f)] == ["x"]  # flushed keys left the log
    assert [s.get(k) for k in "abcdefghx"] == list("ABCDEFGHX")
    assert s.get("bb") is None and s.get("0") is None and s.get("z") is None
    s.close()


def test_newer_sstable_and_tombstones_win(tmp_path):
    s = LSMStore(tmp_path, memtable_max_entries=2, sparse_index_every=1)
    s.put("a", "old")
    s.put("b", "old")      # flush 1
    s.put("a", "new")
    s.delete("b")          # flush 2: a=new, b=tombstone
    assert (s.get("a"), s.get("b")) == ("new", None)
    s.compact()
    (only_sstable,) = tmp_path.glob("sstable-*.sst")
    assert sstable_keys(only_sstable) == ["a"]  # the tombstone for "b" is dropped
    s.close()
    s = LSMStore(tmp_path, memtable_max_entries=2, sparse_index_every=1)
    assert (s.get("a"), s.get("b")) == ("new", None)
    s.close()


def test_range_scan(tmp_path):
    s = LSMStore(tmp_path, memtable_max_entries=3, sparse_index_every=2)
    for i in range(10):
        s.put(f"k{i}", str(i))
    s.delete("k4")
    s.put("k5", "five")
    assert s.scan("k3", "k7") == [("k3", "3"), ("k5", "five"), ("k6", "6")]
    s.close()
