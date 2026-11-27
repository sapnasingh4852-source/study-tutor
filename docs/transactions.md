# Transactions and Isolation

A transaction is a group of statements that must succeed or fail together. The database guarantees ACID properties: atomicity, consistency, isolation, and durability.

## Isolation levels

The SQL standard defines four isolation levels, from weakest to strongest: READ UNCOMMITTED, READ COMMITTED, REPEATABLE READ, and SERIALIZABLE. Stronger levels remove more anomalies but allow less concurrency, so most systems default to READ COMMITTED or REPEATABLE READ.

## READ COMMITTED

Under READ COMMITTED a statement only sees rows committed before that statement started. It prevents dirty reads, where a transaction reads uncommitted data that may later roll back. It still allows non-repeatable reads: reading the same row twice can return different values if another transaction commits in between.

## REPEATABLE READ

Under REPEATABLE READ every read in the transaction sees the same snapshot taken at the start. It prevents dirty reads and non-repeatable reads, because a value read once cannot change later inside the same transaction. The standard still allows phantom reads: a re-run of a range query may return new rows inserted by another transaction. InnoDB reduces phantoms with next-key and gap locks, but the standard definition does not require that.

## SERIALIZABLE

SERIALIZABLE makes concurrent transactions behave as if they ran one after another. It prevents phantoms as well, usually through predicate locks or by aborting conflicting transactions with serialization errors. Applications must be ready to retry those aborts.

## Anomaly summary

Dirty read = reading uncommitted data. Non-repeatable read = the same row changes between two reads. Phantom read = the same range returns different sets of rows. READ UNCOMMITTED allows dirty reads; READ COMMITTED removes them; REPEATABLE READ also removes non-repeatable reads; SERIALIZABLE removes phantoms too.

## Deadlocks

Two transactions can each hold a lock the other needs, so neither can proceed. Databases detect this cycle and abort one transaction, usually the cheaper one. Keeping transactions short and touching tables in a fixed order lowers the chance of deadlocks.