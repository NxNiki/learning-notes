# Chapter 6: Partitioning

**Read:** in progress (started 2026-12) · **Project:** none yet

So far these notes cover two parts of the chapter: skewed workloads and hot spots, and how secondary indexes are partitioned. Key-range vs. hash partitioning, rebalancing and request routing are still to be written.

## In one paragraph

When one machine can't hold or serve all the data, the data is split into partitions (also called shards), and each record belongs to exactly one partition, usually chosen by its primary key. Two problems follow. First, load can be uneven: one partition, or one key, can receive far more traffic than the rest. Second, a secondary index (a lookup by something other than the primary key, such as "all red cars") doesn't line up with how the records were split, so you have to decide how to split the index too. Both problems involve trade-offs that the database can only partly make for you.

## Key ideas

### 1. Skewed workloads and hot spots

**What it is:** partitioning spreads data evenly only if keys are spread evenly and accessed evenly. A *hot spot* is a partition with much more load than the others. The extreme case is a single hot key, such as a celebrity's user ID that receives millions of writes.

**The manual fix for one hot key:** add a small random suffix to the key (for example `user123_00` to `user123_99`), so its writes spread over up to 100 partitions. The cost moves to reads: a read of that key must fetch all 100 pieces and combine them. Use it only for the few keys known to be hot, and keep track of which ones they are.

**Is the book's "for now, you need to think through the trade-offs yourself" still true?** Partly.

- *Partition-level skew* is now often handled automatically. The examples below are from memory, not checked against current docs:
  - Spark 3's adaptive query execution splits oversized join partitions while the query runs.
  - DynamoDB, Bigtable, Spanner and CockroachDB split busy key ranges and move them to other servers.
  - Redshift's automatic table optimization chooses distribution and sort keys from query history.
  - Flink SQL can aggregate partly on each worker before the shuffle, so a hot key sends fewer rows.
- *Single-key skew* still needs the application's decision. A single key lives on one partition. Whether it can be split depends on things only the application knows: does the key need strict ordering (Kafka sends all events of one key to one partition precisely to keep their order), does it need atomic updates, and can readers afford to combine the pieces?

### 2. Secondary indexes: the example

The same six cars are used for both index designs. The cars are partitioned by ID: IDs 0–499 on partition 0, 500–999 on partition 1. Two secondary indexes are declared, one on `color` and one on `make`.

| Partition | Cars stored there |
| --- | --- |
| 0 | 191 red Honda, 214 black Dodge, 306 red Ford |
| 1 | 515 silver Ford, 768 red Volvo, 893 silver Audi |

Neither index design moves the cars. Only the index is split differently.

### 3. Document-partitioned (local) secondary index

**What it is:** each partition indexes only its own cars. The index is an extra lookup structure kept next to each partition's data. The same entry name exists on several partitions, each copy holding different IDs:

| Index entry | Partition 0 | Partition 1 |
| --- | --- | --- |
| `color:red` | [191, 306] | [768] |
| `color:black` | [214] | [] |
| `color:silver` | (none) | [515, 893] |
| `make:Ford` | [306] | [515] |

**Write:** inserting car 768 (red Volvo) touches only partition 1. It stores the car and adds 768 to its own `color:red` and `make:Volvo` entries. Partition 0 is not involved.

**Read:** no partition knows all the red cars, so "find red cars" goes to every partition. Partition 0 answers [191, 306], partition 1 answers [768], and the results are combined into [191, 306, 768]. This is called *scatter/gather*. With many partitions, every search waits for the slowest one.

**Analogy:** each library branch has a card catalogue only for its own books.

### 4. Term-partitioned (global) secondary index

**What it is:** one index covering all cars, itself split by the indexed value (the *term*), independent of where the cars live. With the same split points as the book's Figure 6-5 (colours a–r and makes a–f on partition 0, the rest on partition 1):

| Partition | Index entries stored there |
| --- | --- |
| 0 | `color:black` [214]; `color:red` [191, 306, 768]; `make:Audi` [893]; `make:Dodge` [214]; `make:Ford` [306, 515] |
| 1 | `color:silver` [515, 893]; `color:yellow` []; `make:Honda` [191]; `make:Volvo` [768] |

Each entry now lives in one place and lists cars from both partitions. For example, `color:red` is on partition 0 but includes car 768, which is stored on partition 1.

**Write:** inserting car 768 stores the car on partition 1, adds 768 to `color:red` on partition 0, and adds it to `make:Volvo` on partition 1. One insert touches two partitions. Keeping all of those exact would need a distributed transaction (one change committed across several partitions), so most systems update a global index asynchronously: a new car may not appear in search right away. DynamoDB's global secondary indexes work this way.

**Read:**

| Query | Index lookups | Partitions asked |
| --- | --- | --- |
| Red cars | `color:red` → [191, 306, 768] | 0 only |
| Red Ford | `color:red` ∩ `make:Ford` [306, 515] = [306] | 0 only (both entries are there) |
| Red Volvo | `color:red` (partition 0) ∩ `make:Volvo` [768] (partition 1) = [768] | 0 and 1 |

The catch: the index returns IDs, and the cars still have to be fetched. Car 768 is on partition 1, so fetching full documents can still reach several partitions. What improves is that the search itself no longer asks every partition.

**Range vs. hash of the term:** splitting by range (a–r, s–z) keeps range queries on the indexed value possible. For example, an index on price could answer "10,000 to 20,000" from one or two partitions. Splitting by a hash of the term spreads entries more evenly but loses range queries.

**Link to hot spots:** every write and search for red cars goes to `color:red` on partition 0. If red is far more common than other colours, partition 0 becomes a hot spot. A local index spreads `color:red` over all partitions and avoids this.

**Analogy:** one central card catalogue, split alphabetically across buildings.

### 5. Local vs. global index, side by side

| | Document-partitioned (local) | Term-partitioned (global) |
| --- | --- | --- |
| Where `color:red` lives | A piece on every partition, each with only that partition's cars | One partition, with all red cars |
| Writing one car | One partition | The car's partition plus each partition holding its index entries |
| Searching one term | Every partition (scatter/gather) | One partition |
| Index freshness | Updated with the write | Usually updated slightly later |
| A very common term | Load spread over all partitions | One partition takes all of it |
| Suits | Write-heavy workloads where a search can afford to ask every partition | Read-heavy workloads that need fast searches on one term and can accept a short indexing delay |

## Where I meet this at work

- **Redshift distribution keys:** a distribution key where one value holds a large share of the rows is single-key skew, and no optimizer removes it. Typical culprits are a test account, a bot user, `NULL` or `'unknown'`. Check the row count per distribution key value before choosing one.
- **Kafka message keys:** all events with one key go to one partition, to keep their order. A hot key means a hot partition and one overloaded consumer.
- **S3 partition columns** (for example `dt=`): a query filtering on a column that isn't a partition column scans every partition. That's the scatter/gather cost of a local index, with files instead of servers.

## Questions I still have

- Key-range vs. hash partitioning, rebalancing and request routing (the rest of the chapter): not yet in these notes.
- Which systems use which index design, and how far behind their global indexes lag in practice. Check in each system's docs (DynamoDB, Elasticsearch, Cassandra, MongoDB).

## Terms

| Term | Plain meaning |
| --- | --- |
| Partition (shard) | One piece of a dataset that is split across machines; each record belongs to exactly one |
| Skew | Load or data spread unevenly over partitions |
| Hot spot | A partition (or key) with much more load than the others |
| Secondary index | A lookup by a field other than the primary key, such as colour |
| Document-partitioned (local) index | Each partition indexes only its own records |
| Term-partitioned (global) index | One index over all records, split by the indexed value |
| Term | One indexed value, such as `color:red` |
| Scatter/gather | Send a query to every partition, then combine the answers |
| Distributed transaction | One change committed atomically across several partitions or machines |
