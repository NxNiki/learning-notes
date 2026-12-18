# Learning notes

Personal study notes on math models, programming, data/ML engineering, AI engineering, algorithm practice and papers. Each topic lives in its own folder. New topics follow the template: notes written from first principles, a from-scratch implementation, and tests that check the code against the worked examples in the notes. Older course notes were copied in from their original repos as they were.

## Layout

```
.
├── math-models/                 statistical and mathematical models
│   └── hidden-markov-models/    HMM derivations + NumPy implementation
├── programming/                 languages and tools: sql, git, python, cpp, javascript, docker, web APIs
├── data-engineering/            data engineering, dbt + Jinja, PySpark, AWS / SageMaker ML
├── data-science/                statistics and experimentation: A/B testing
├── ai-engineering/              LLM agents, multi-agent systems, RAG and vector search
├── algorithms/                  leetcode notebooks (python) and SQL problems
├── papers/                      journal-club notes
├── interview-prep/              interview guides by role: data science
├── _templates/                  template for new topics
└── requirements.txt
```

## Topics

| Area | Topic | Source | Status |
| --- | --- | --- | --- |
| Math models | [Hidden Markov Models](math-models/hidden-markov-models/) | own derivations | Complete |
| Programming | [SQL](programming/sql/) | Mosh course | Course notes |
| Programming | [Git](programming/git/) | DataCamp course | Course notes |
| Programming | [Python](programming/python/) | Mosh course | Course notes |
| Programming | [Python context managers](programming/python/context-managers/) | own notes | Complete |
| Programming | [Web APIs with FastAPI](programming/web-apis/) | own notes + toy shop API | Complete |
| Programming | [C++](programming/cpp/) | C++ Primer, Mosh course | Course notes |
| Programming | [JavaScript](programming/javascript/) | Udemy, Galvanize prep | Course notes |
| Programming | [Docker](programming/docker/) | Mosh course | Course notes |
| Data engineering | [dbt and Jinja](data-engineering/dbt/) | own guide + toy project | Complete |
| Data engineering | [Intro to data engineering](data-engineering/intro/) | Coursera | Course notes |
| Data engineering | [PySpark](data-engineering/pyspark/) | Udemy, Databricks | Course notes |
| Data engineering | [Designing Data-Intensive Applications](data-engineering/designing-data-intensive-applications/) | Kleppmann, own notes + toy projects | In progress |
| Data engineering | [AWS and SageMaker ML](data-engineering/aws-ml/) | Udemy, Udacity | Course notes |
| Data science | [A/B testing basics](data-science/ab-testing/) | own notes, with worked examples | Notes written; no code yet |
| AI engineering | [Agentic systems with LLMs](ai-engineering/agentic-llm-systems/) | own guide + toy agentic BI system | Complete |
| Algorithms | [LeetCode](algorithms/leetcode/) | own solutions | Ongoing |
| Papers | [Journal club](papers/) | own notes | Ongoing |
| Interview prep | [Data scientist](interview-prep/data-science/) | own guide | Guide written; prep not started |

## Books

Book PDFs and their extracted text live in the private [books](https://github.com/NxNiki/books) repo (copyrighted material stays out of this public one). Notes written from them belong here, as topics.

| Book | Text | Notes |
| --- | --- | --- |
| Martin Kleppmann, *Designing Data-Intensive Applications* (O'Reilly, 2017) | [books/ddia](https://github.com/NxNiki/books/tree/main/ddia) | [in progress](data-engineering/designing-data-intensive-applications/) |

## Learning goals

Books and papers to read next, chosen to understand how data systems work underneath, not one tool at a time. Editions are the latest I knew of in December 2026; check for newer ones before buying. When one is started, it gets a topic folder and a row in the Books table.

### 1. How data moves between systems

Goal: understand how data crosses the network, how services call each other or exchange messages, and how stream processors like Kafka and Flink work. Read alongside DDIA (its chapters 4 and 11 cover the same ground from the data side).

| Order | Material | Why | Status |
| --- | --- | --- | --- |
| 1 | Roberto Vitillo, *Understanding Distributed Systems* (2nd ed., 2022) | Short overview from TCP, TLS and DNS through API design and messaging to scaling and failure handling | not started |
| 2 | Jay Kreps, "The Log: What every software engineer should know about real-time data's unifying abstraction" (2013, free essay) | Why Kafka exists: the log as the backbone between systems. Connects to the DDIA key-value store project | not started |
| 3 | Tyler Akidau, Slava Chernyak, Reuven Lax, *Streaming Systems* (O'Reilly, 2018) | Event time vs. processing time, watermarks, windows, exactly-once processing: the concepts Flink is built on | not started |
| 4 | Ilya Grigorik, *High Performance Browser Networking* (free at hpbn.co) | TCP, TLS, HTTP/1.1 and HTTP/2, and why latency matters more than bandwidth | not started |
| 5 | Sam Newman, *Building Microservices* (2nd ed., O'Reilly, 2021) | How services communicate: request-response vs. events, REST vs. gRPC vs. message brokers, failures between services | not started |
| 6 | JJ Geewax, *API Design Patterns* (Manning, 2021) | Designing APIs: naming, pagination, long-running operations, retries that are safe to repeat | not started |
| 7 | Gwen Shapira et al., *Kafka: The Definitive Guide* (2nd ed., O'Reilly, 2021) | Kafka in depth: partitions, consumer groups, replication, delivery guarantees. Best read while using Kafka | not started |
| 8 | Joseph M. Hellerstein et al., "Serverless Computing: One Step Forward, Two Steps Back" (CIDR 2019), plus the AWS Lambda Developer Guide | The limits built into functions such as AWS Lambda; cold starts, concurrency, and retried asynchronous calls (handlers must be safe to run twice) | not started |

### 2. Java as a second language

Goal: read Kafka, Flink and Spark source code and their JVM errors, and write a small streaming job. Python and SQL stay the main languages; Java starts around DDIA chapter 11. LeetCode practice in Java helps with the standard library but does not cover structure, concurrency, the JVM or build tools, so the books and the project below do.

| Order | Material | Why | Status |
| --- | --- | --- | --- |
| 1 | Cay Horstmann, *Core Java for the Impatient* (3rd ed., Addison-Wesley, 2022) | Compact, for readers who know another language: generics, lambdas and streams, concurrency, modules | not started |
| 2 | Project: a Gradle project with JUnit tests that reads events from a local Kafka, aggregates them per minute and writes the results to Postgres; then the same job in Flink | Build tools, concurrency, serialization and event time in one piece of work; doubles as the DDIA chapter 11 project | not started |
| 3 | Joshua Bloch, *Effective Java* (3rd ed., Addison-Wesley, 2018) | How to write and read idiomatic Java, after a first project | not started |
| 4 | Brian Goetz et al., *Java Concurrency in Practice* (Addison-Wesley, 2006) | The standard work on Java concurrency. Only if writing or debugging Flink or Kafka internals | optional |

### 3. Data for AI agents

Goal: build the data side of agents: correct numbers through a semantic layer, retrieval that stays current, access limited to what the user may see, and evaluation that shows whether an agent works and what it costs. Semantic layers, retrieval and agent patterns are already covered in [Agentic systems with LLMs](ai-engineering/agentic-llm-systems/) and its [resource notes](ai-engineering/agentic-llm-systems/resources/); this goal adds evaluation, governed access and data contracts.

| Order | Material | Why | Status |
| --- | --- | --- | --- |
| 1 | Chip Huyen, *AI Engineering* (O'Reilly, 2024), chapters 3 and 4 (evaluation) | How to evaluate model and agent output: exact answers, model-as-judge, building an evaluation pipeline. Chapter 6 is already in the resource notes | not started |
| 2 | Hamel Husain, "Your AI Product Needs Evals" (2024, blog post) | A practical method: look at real traces, turn failures into test cases, track them over time | not started |
| 3 | Model Context Protocol specification, the Authorization section (modelcontextprotocol.io) | How an agent gets data through a governed tool with the user's own permissions, instead of shared database credentials | not started |
| 4 | Andrew Jones, *Driving Data Quality with Data Contracts* (Packt, 2023) | Agreed schemas and guarantees between data producers and consumers; an agent is a consumer that cannot notice a silent change | not started |
| 5 | Project: an evaluation pipeline for the toy BI agent in `ai-engineering/agentic-llm-systems/`: a question set with known answers, a run log (question, SQL, answer, tokens, cost, time), accuracy and cost per run over time, and a test that the agent cannot read rows outside the user's permissions | Evaluation, cost tracking and access control as an ordinary data pipeline | not started |
| 6 | Project: incremental refresh for the guide's retriever: re-embed only changed documents, remove deleted ones, record where each chunk came from | Keeping retrieval current is change data capture with a vector index at the end; connects to DDIA chapter 11 | not started |

### 4. Engineering practice

Goal: write code that a team can keep changing safely: tests that catch real bugs without breaking on every refactor, code review, and documentation. The testing rules I apply at work (which tests earn their place) draw on chapter 12, so the testing part is read first.

| Order | Material | Why | Status |
| --- | --- | --- | --- |
| 1 | Titus Winters, Tom Manshreck, Hyrum Wright (eds.), *Software Engineering at Google* (O'Reilly, 2020; free at [abseil.io/resources/swe-book](https://abseil.io/resources/swe-book)), chapters 11 to 14: "Testing Overview", "Unit Testing", "Test Doubles", "Larger Testing" | Test behaviour through public APIs, one test per behaviour; why brittle tests cost more than they catch; when to use fakes instead of mocks; where unit tests stop and larger tests start | not started |
| 2 | Same book, chapters 8 to 10: "Style Guides and Rules", "Code Review", "Documentation" | How rules, reviews and docs keep a shared codebase readable | not started |
| 3 | Same book, chapters 15 and 21 to 24: "Deprecation", "Dependency Management", "Large-Scale Changes", "Continuous Integration", "Continuous Delivery" | Changing and shipping code that many people depend on | optional |

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest                                   # run every topic's tests
python math-models/hidden-markov-models/hmm.py   # HMM demo
```

## Conventions

- One folder per topic, starting from [`_templates/topic-template.md`](_templates/topic-template.md).
- Math is written in GitHub-flavored Markdown: display formulas in ` ```math ` blocks; diagrams in ` ```mermaid ` blocks, or fixed-width text when the layout needs a grid mermaid cannot produce.
- Every worked example in the notes has a matching test, so the notes and the code cannot drift apart.
- Course slides, textbooks and paper PDFs are not committed. The original per-course repos keep them.
