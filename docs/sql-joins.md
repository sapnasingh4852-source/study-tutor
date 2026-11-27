# SQL Joins

A join combines rows from two tables using a condition, usually equality between a foreign key and a primary key. The join type decides what happens to rows that find no match.

## Inner join

`INNER JOIN` returns only rows that match on both sides. If a customer has no orders, that customer vanishes from the result. Inner joins are the default and the most common, and they are usually the most efficient because the optimizer can reorder them freely.

## Left outer join

`LEFT JOIN` returns every row from the left table, plus matching rows from the right table. When there is no match, the right-side columns are NULL. Counting orders per customer with `LEFT JOIN orders` and `COUNT(o.id)` keeps customers with zero orders; counting `COUNT(*)` would wrongly report one because the NULL row still counts.

## Right and full outer joins

`RIGHT JOIN` is the mirror of LEFT: all rows from the right table survive, unmatched left columns become NULL. `FULL OUTER JOIN` keeps unmatched rows from both sides. MySQL does not support FULL OUTER JOIN directly; the usual workaround is a LEFT JOIN unioned with the unmatched side of a RIGHT JOIN.

## Cross join

`CROSS JOIN` returns the Cartesian product: every row of the first table paired with every row of the second. Ten rows joined with ten rows gives one hundred. Cross joins are useful for generating combinations, and dangerous when a join condition is forgotten by accident.

## Semi and anti joins

A semi join keeps left rows that have at least one match without duplicating them. In SQL this is written with `EXISTS` or `IN`. An anti join keeps left rows with no match, written with `NOT EXISTS`. Both avoid the row multiplication that a plain join can cause.

## NULL pitfall

Comparisons with NULL use `IS NULL`, not `= NULL`, because NULL means unknown and any equality test against it yields unknown rather than true. Outer joins create NULLs, so filters on the outer table usually belong in the ON clause; in the WHERE clause they quietly turn the outer join into an inner join.