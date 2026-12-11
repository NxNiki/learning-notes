# Key-value store, in four stages

A small key-value store built from scratch in Python, following DDIA chapter 3 ("Storage and retrieval"). Each stage fixes the main weakness of the one before, so the trade-offs show up as code you wrote and numbers you measured.

| Stage | File | Idea | Main weakness it leaves |
| --- | --- | --- | --- |
| 1 | `log_store.py` | Append every write to one file; a read scans the whole file | Reads get slower as the file grows |
| 2 | `hash_index_store.py` | Keep an in-memory map from key to byte offset (Bitcask) | The file grows forever; every key must fit in memory |
| 3 | `segmented_store.py` | Split the log into segments; compact old segments | Still one index entry per key; no range queries |
| 4 | `lsm_store.py` | Memtable + write-ahead log + sorted SSTables with a sparse index (LevelDB, RocksDB) | Reads of missing keys check every SSTable (try a Bloom filter) |

## What is provided

- `kv_record.py` (complete): the on-disk record format, with a CRC32 checksum to detect torn writes and a flag for tombstones (deletion records).
- `log_store.py`, `hash_index_store.py`, `segmented_store.py`, `lsm_store.py`: classes with their methods and docstrings that say what each method must do. Every method raises `NotImplementedError` until you write it.
- `test_kv_store.py`: the specification. Contract tests that every stage must pass (put, get, overwrite, delete, reopen, a torn final write, 600 random operations checked against a Python dict), then tests specific to each stage.
- `conftest.py`: reports the tests of an unbuilt stage as skipped, so `pytest` at the repository root stays green while you work.

## How to work

```bash
cd data-engineering/designing-data-intensive-applications/projects/kv-store
pytest -k "1-log"        # stage 1 contract tests
pytest -k "2-hash or hash_index"
pytest -k "3-segmented or segments"
pytest -k "4-lsm or sstable or memtable or range_scan"
```

Build one stage at a time. When a stage passes, measure it before moving on: time 10,000 puts and 1,000 gets with a growing file, and write the numbers in the chapter 3 notes. Each stage's docstring ends with questions to answer there.

## Exercises after stage 4

1. Add a Bloom filter per SSTable and measure gets of missing keys before and after.
2. Call `os.fsync` after each write and measure how much slower puts get. That gap is the price of durability.
3. Replace the full-load `scan` with a streaming `heapq.merge` over the SSTables.
4. Run compaction in a background thread while writes continue.
