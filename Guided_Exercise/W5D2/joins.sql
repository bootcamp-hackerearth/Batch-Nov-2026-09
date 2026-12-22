USE library_db;
 -- 1. List every loan with member and book details using INNER JOIN.
SELECT l.loan_id, m.member_id, m.name AS member_name,
b.book_id, b.title AS book_title, b.author,
l.loan_date, l.due_date, l.return_date
FROM loans l INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b ON l.book_id = b.book_id;
-- | loan_id | member_id | member_name   | book_id | book_title        | author        | loan_date  | due_date   | return_date |
-- +---------+-----------+---------------+---------+-------------------+---------------+------------+------------+-------------+
-- |       1 |         1 | Jane Doe      |       1 | Python Basics     | John Smith    | 2026-12-06 | 2026-12-13 | NULL        |
-- |       2 |         2 | Joe Smith     |       2 | Flask Development | David Miller  | 2026-12-07 | 2026-12-14 | NULL        |
-- |       3 |         3 | John Wilson   |       3 | Java Programming  | Robert Martin | 2026-12-08 | 2026-12-15 | NULL        |
-- |       4 |         4 | Emily Brown   |       4 | SQL for Beginners | James Brown   | 2026-12-09 | 2026-12-16 | 2026-12-12  |
-- |       5 |         5 | Michael Davis |       5 | Web Development   | Sarah Wilson  | 2026-12-10 | 2026-12-17 | NULL        |

-- 2. Find members who have never borrowed a book using LEFT JOIN.
SELECT m.member_id, m.name, m.email
FROM members m LEFT JOIN loans l ON m.member_id = l.member_id
WHERE l.loan_id IS NULL;
-- Empty set (0.05 sec)

-- 3. Find different books written by the same author using SELF JOIN.
INSERT INTO books (title, author, isbn, published_year, available_copies)
VALUES ('Advanced Python', 'John Smith', 'ISBN106', 2025, 3);
-- Query OK, 1 row affected (0.12 sec)

SELECT b1.author, b1.title AS book_title_1, b2.title AS book_title_2
FROM books b1 INNER JOIN books b2 ON b1.author = b2.author AND b1.book_id < b2.book_id
ORDER BY b1.author;

-- | author     | book_title_1  | book_title_2    |
-- +------------+---------------+-----------------+
-- | John Smith | Python Basics | Advanced Python |

-- 4. Four-table report: List loan details, member information, borrowed book details,
-- and other books written by the same author.
SELECT l.loan_id, m.name AS member_name,
b.title AS borrowed_book, b.author,
l.loan_date, l.due_date, l.return_date,
b2.title AS another_book_by_same_author
FROM loans l INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b ON l.book_id = b.book_id
LEFT JOIN books b2 ON b.author = b2.author AND b.book_id <> b2.book_id
ORDER BY m.name, b.title;
-- +---------+---------------+-------------------+---------------+------------+------------+-------------+-----------------------------+
-- | loan_id | member_name   | borrowed_book     | author        | loan_date  | due_date   | return_date | another_book_by_same_author |
-- +---------+---------------+-------------------+---------------+------------+------------+-------------+-----------------------------+
-- |       4 | Emily Brown   | SQL for Beginners | James Brown   | 2026-12-09 | 2026-12-16 | 2026-12-12  | NULL                        |
-- |       1 | Jane Doe      | Python Basics     | John Smith    | 2026-12-06 | 2026-12-13 | NULL        | Advanced Python             |
-- |       2 | Joe Smith     | Flask Development | David Miller  | 2026-12-07 | 2026-12-14 | NULL        | NULL                        |
-- |       3 | John Wilson   | Java Programming  | Robert Martin | 2026-12-08 | 2026-12-15 | NULL        | NULL                        |
-- |       5 | Michael Davis | Web Development   | Sarah Wilson  | 2026-12-10 | 2026-12-17 | NULL        | NULL                        |
