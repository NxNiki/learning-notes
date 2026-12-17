# Designing Data-Intensive Applications

Chapter notes on Martin Kleppmann, *Designing Data-Intensive Applications* (O'Reilly, 2017, first edition), and small projects that make the ideas concrete. The book explains how storage engines, replication, partitioning, transactions and batch and stream processing work underneath the tools a data engineer uses every day.

The book's text is in the private [books](https://github.com/NxNiki/books/tree/main/ddia) repo. Notes here are written in my own words; no text from the book is copied in.

**How to work through it:** read a chapter, write its notes from [`chapter-template.md`](chapter-template.md) as `chNN-<short-name>.md`, and build the project for that chapter if it has one. A project is worth building when the behaviour (a crash mid-write, replication lag, a race between transactions) is hard to picture from the text.

## Reading order

Chapter numbers are from the first edition. The order puts the chapters closest to data engineering work first.

| Order | Chapter | Notes | Project |
| --- | --- | --- | --- |
| 1 | 1. Reliable, scalable and maintainable applications | not started | – |
| 2 | 2. Data models and query languages | not started | – |
| 3 | 3. Storage and retrieval | not started | [key-value store](projects/kv-store/): skeleton ready |
| 4 | 4. Encoding and evolution | not started | schema change with Avro or Protobuf (planned) |
| 5 | 10. Batch processing | not started | idempotent daily job (planned) |
| 6 | 11. Stream processing | not started | change data capture from Postgres (planned) |
| 7 | 5. Replication | not started | leader and followers with lag (planned) |
| 8 | 6. Partitioning | [in progress](ch06-partitioning.md): skew and hot spots, partitioning secondary indexes | – |
| 9 | 7. Transactions | not started | isolation anomalies in two `psql` sessions (planned) |
| 10 | 8. The trouble with distributed systems | not started | – |
| 11 | 9. Consistency and consensus | not started | – |
| 12 | 12. The future of data systems | not started | – |

## Projects

| Project | Chapter | What it builds |
| --- | --- | --- |
| [`projects/kv-store/`](projects/kv-store/) | 3 | A key-value store in four stages: append-only log, hash index, segments with compaction, LSM-tree |

## Running the tests

```bash
pytest data-engineering/designing-data-intensive-applications
```

A stage that is not built yet is reported as skipped, not failed.
