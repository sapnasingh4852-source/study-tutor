# Database Normalization

Normalization organizes columns and tables so that data is stored once and update anomalies are avoided. Each normal form is a rule about which dependencies are allowed.

## First normal form (1NF)

A relation is in 1NF when every column holds a single atomic value. No cell may contain a list, a set, or a repeating group. A table of orders with a column `items = "pen, book"` is not in 1NF. The usual fix is a separate order_items table with one row per item.

## Second normal form (2NF)

A relation is in 2NF when it is in 1NF and every non-key column depends on the whole primary key, not on part of it. This only matters for composite keys. In a table `(student_id, course_id) -> student_name`, student_name depends only on student_id, so it is a partial dependency. Moving student_name to a students table brings the schema to 2NF.

## Third normal form (3NF)

A relation is in 3NF when it is in 2NF and no non-key column depends on another non-key column. In `(employee_id) -> dept_id -> dept_name`, dept_name is transitively dependent on the key through dept_id. Splitting departments into their own table removes that transitive dependency. The rule of thumb: every non-key column must depend on the key, the whole key, and nothing but the key.

## Boyce-Codd normal form (BCNF)

BCNF is stricter than 3NF. A relation is in BCNF when, for every functional dependency X -> Y, X is a superkey. 3NF still allows a non-superkey determinant when the dependent attribute is part of a candidate key; BCNF does not. Example: `(student, subject) -> teacher` and `teacher -> subject`. Here teacher determines subject but is not a superkey, so the relation is in 3NF but not BCNF. Decomposing into `(student, teacher)` and `(teacher, subject)` gives BCNF.

## Practical guidance

Most production schemas stop at 3NF and denormalize only for measured performance reasons. BCNF matters when a table has overlapping candidate keys. Normalization reduces redundancy; denormalization trades redundancy for fewer joins.