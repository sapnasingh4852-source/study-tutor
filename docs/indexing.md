# Indexes

An index is an auxiliary structure that lets the database find rows without scanning the whole table. Most relational databases implement indexes as B-trees, which keep keys sorted and support equality and range lookups in logarithmic time.

## Clustered index

A clustered index defines the physical order of the table rows. The leaf level of the index is the table itself, so there can be only one clustered index per table. Range queries such as `WHERE created_at BETWEEN ...` are fast because matching rows sit next to each other on disk. In InnoDB the primary key is the clustered index, and secondary indexes store the primary key value as their row pointer.

## Nonclustered index

A nonclustered index is a separate structure whose leaves store the index key plus a pointer to the row. A lookup first searches the index, then follows the pointer to fetch remaining columns. This extra step is called a bookmark lookup. A nonclustered index helps most when the query filters or sorts on its key columns and needs few columns back.

## Composite indexes and the leftmost prefix

For a composite index on `(last_name, first_name)`, the database can use the index for conditions on last_name alone, on last_name and first_name together, but not on first_name alone. This is the leftmost prefix rule. Put the most selective equality column first, and range columns last, because a range condition stops the index from being used for later columns.

## Covering indexes

An index is covering for a query when it contains every column the query needs. The engine answers from the index alone and skips the row lookup. Adding an INCLUDE column on a nonclustered index, or selecting only indexed columns, produces a covering plan and often a large speedup on read-heavy workloads.

## When indexes hurt

Every index must be updated on insert, update, and delete, and it consumes storage. Low-selectivity indexes, such as one on a boolean flag, rarely help because the engine still reads many rows. Unused indexes are pure write overhead and should be dropped.