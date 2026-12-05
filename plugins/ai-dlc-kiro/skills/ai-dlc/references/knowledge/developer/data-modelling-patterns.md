# Data Modelling Patterns

Designing data models for relational and key-value or document stores. The choice of store follows from the access patterns.

## Relational or key-value/document?

| Factor | Relational | Key-value or document (partitioned) |
|--------|-----------|-------------------------------------|
| Access patterns | Ad hoc, complex joins | Known, predictable queries |
| Consistency | Strong, multi-table transactions | Eventual by default; strong where offered |
| Scaling | Vertical, with read replicas for reads | Horizontal, automatic partitioning |
| Schema | Enforced by the database | Enforced by the application |
| Cost | Provisioned capacity | Per request, or provisioned throughput |

Choose relational for ad hoc reporting, multi-table transactions and changing queries. Choose partitioned key-value or document stores when the access patterns are fixed, latency must stay low at any scale, and operations should be minimal.

## Normal forms (relational)
- 1NF: atomic values, no repeating groups.
- 2NF: every non-key column depends on the whole key.
- 3NF: no column depends on another non-key column.
- Model to 3NF for transactional work. Denormalise deliberately for read-heavy paths (materialised views, read replicas).

## Single-table design (partitioned stores)
One table holds several entity types, using overloaded partition and sort keys.

Process:
1. List the entities and their relationships.
2. Write down every access pattern and the query that serves it.
3. Design partition and sort key patterns that serve those queries, with type prefixes such as `USER#123` and `ORDER#2024-01-15#456`.
4. Add secondary indexes for further access patterns (an inverted index, a sparse index).

Rules:
- The partition key spreads load evenly; avoid hot partitions.
- The sort key allows range queries and hierarchy (`begins with ORDER#`).
- Composite sort keys serve multi-level queries (`STATUS#pending#DATE#2024-01-15`).
- Keep a one-to-many collection under one partition key so it can be written in one transaction.
- Many-to-many: store the relationship as an item in both directions (an adjacency list).

## Entity-relationship modelling
- Start with a conceptual diagram: entities, attributes, relationships (one-to-one, one-to-many, many-to-many), with cardinality and optionality. These drive the schema.
- Relational many-to-many: a join table with foreign keys to both sides.

## Indexes
Partitioned stores:
- A global secondary index has a different partition key and is eventually consistent. Use it for other query patterns.
- A local secondary index shares the partition key and can be strongly consistent, but must be declared when the table is created.
- Keep secondary indexes to about five to eight; each adds write cost.
- Use a sparse index (only items with the attribute appear) for filtered queries.

Relational:
- Index the columns used in filters, joins and ordering.
- Put the most selective column first in a composite index.
- Each index slows writes and uses storage; do not over-index.
- Check the query plan to confirm the intended index is used.

## Schema versioning
- Store a schema version on every item or row.
- Read old and new versions backward-compatibly in application code.
- Use numbered, repeatable migration scripts.
- Never drop a column in production without a deprecation period. Add new columns as nullable first.

## Data migration
- Dual write: write to old and new stores during the transition. Complex, but no downtime.
- Batch extract, transform and load: a one-time move inside a maintenance window.
- Change data capture: stream changes from source to target. Best for live migration.
- Always run a dry-run validation first. Compare row counts and checksums before you commit.

## Anti-patterns
- Modelling a partitioned store like a relational schema, then scanning it.
- A hot partition key such as a date or a constant.
- Dropping a column in the same release that stops using it.
- An unbounded number of secondary indexes.
