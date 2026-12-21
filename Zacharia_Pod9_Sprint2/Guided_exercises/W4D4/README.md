# W4D4 — MySQL `library_db` Schema & Constraints

## Problem Statement
Connect to MySQL and design the `library_db` database containing `books`, `members`, and `loans` tables with primary and foreign keys, enforce `UNIQUE` and `CHECK` constraints, validate them with invalid insert test cases, and save the DDL in `schema.sql`.

## Files
- `schema.sql` — Creates `library_db` with `books`, `members`, and `loans` tables, primary/foreign keys, `UNIQUE`, and `CHECK` constraints.
- `test_constraints.sql` — Valid seed inserts plus commented invalid insert test cases for `UNIQUE`, `CHECK`, and `FOREIGN KEY` constraints.

## Connect & Run in MySQL

`MySQL80` is installed as a Windows service. Connect with the MySQL CLI (or MySQL Workbench):

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

Then run from the `W4D4` directory:

```sql
SOURCE schema.sql;
SOURCE test_constraints.sql;
```

Uncomment any of the invalid `INSERT` statements in `test_constraints.sql` to verify MySQL rejects them with `ERROR 1062` (UNIQUE), `ERROR 3819` (CHECK), or `ERROR 1452` (FOREIGN KEY).
