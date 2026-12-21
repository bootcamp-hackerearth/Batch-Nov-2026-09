# W4D4 — MySQL `library_db` Schema & Constraints

## Files
- `schema.sql` — Creates `library_db` with `books`, `members`, and `loans` tables, primary/foreign keys, `UNIQUE`, and `CHECK` constraints.
- `test_constraints.sql` — Valid seed inserts plus commented invalid insert test cases for `UNIQUE`, `CHECK`, and `FOREIGN KEY` constraints.

## Connect & Run in MySQL

`MySQL80` is installed as a Windows service. Connect with the MySQL CLI (or MySQL Workbench):

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

Then run:

```sql
SOURCE C:/Users/zacha/OneDrive/Desktop/ust_project/sprint 2/Batch-Nov-2026-09/Zacharia_Pod9_Sprint2/Guided_exercises/W4D4/schema.sql;
SOURCE C:/Users/zacha/OneDrive/Desktop/ust_project/sprint 2/Batch-Nov-2026-09/Zacharia_Pod9_Sprint2/Guided_exercises/W4D4/test_constraints.sql;
```

Uncomment any of the invalid `INSERT` statements in `test_constraints.sql` to verify MySQL rejects them with `ERROR 1062` (UNIQUE), `ERROR 3819` (CHECK), or `ERROR 1452` (FOREIGN KEY).
