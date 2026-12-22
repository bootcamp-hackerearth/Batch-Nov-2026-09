USE library_db;
-- 1. Find books borrowed more than average 
SELECT b.book_id, b.title, COUNT(l.loan_id) AS total_loans
FROM books b
LEFT JOIN loans l ON b.book_id = l.book_id
GROUP BY b.book_id, b.title
HAVING COUNT(l.loan_id) > (SELECT AVG(book_loan_count)FROM (
        SELECT COUNT(loan_id) AS book_loan_count FROM loans GROUP BY book_id) AS loan_counts
);
--Empty set (0.06 sec)

-- 2. Find members who currently have an active loan.
SELECT m.member_id, m.name, m.email FROM members m
WHERE EXISTS (SELECT 1 FROM loans l WHERE l.member_id = m.member_id AND l.return_date IS NULL);
-- | member_id | name          | email             |
-- +-----------+---------------+-------------------+
-- |         1 | Jane Doe      | jane@gmail.com    |
-- |         2 | Joe Smith     | joe@gmail.com     |
-- |         3 | John Wilson   | john@gmail.com    |
-- |         5 | Michael Davis | michael@gmail.com |

-- 3. Find each member's latest loan using a correlated subquery.
SELECT m.member_id, m.name,
    l.loan_id, l.book_id, l.loan_date, l.due_date, l.return_date
FROM members m INNER JOIN loans l ON m.member_id = l.member_id
WHERE l.loan_date = (SELECT MAX(l2.loan_date) FROM loans l2 WHERE l2.member_id = m.member_id);
-- | member_id | name          | loan_id | book_id | loan_date  | due_date   | return_date |
-- +-----------+---------------+---------+---------+------------+------------+-------------+
-- |         1 | Jane Doe      |       1 |       1 | 2026-12-06 | 2026-12-13 | NULL        |
-- |         2 | Joe Smith     |       2 |       2 | 2026-12-07 | 2026-12-14 | NULL        |
-- |         3 | John Wilson   |       3 |       3 | 2026-12-08 | 2026-12-15 | NULL        |
-- |         4 | Emily Brown   |       4 |       4 | 2026-12-09 | 2026-12-16 | 2026-12-12  |
-- |         5 | Michael Davis |       5 |       5 | 2026-12-10 | 2026-12-17 | NULL        |

-- 4. Rewrite the loan statistics report using WITH (CTE).
-- Show each book's total number of loans and available copies.
WITH BookLoanStats AS (
    SELECT
        b.book_id,
        b.title,
        b.available_copies,
        COUNT(l.loan_id) AS total_loans
    FROM books b
    LEFT JOIN loans l ON b.book_id = l.book_id
    GROUP BY b.book_id, b.title, b.available_copies
)
SELECT *
FROM BookLoanStats
ORDER BY total_loans DESC;
-- | book_id | title             | available_copies | total_loans |
-- +---------+-------------------+------------------+-------------+
-- |       1 | Python Basics     |                5 |           1 |
-- |       2 | Flask Development |                3 |           1 |
-- |       3 | Java Programming  |                4 |           1 |
-- |       4 | SQL for Beginners |                6 |           1 |
-- |       5 | Web Development   |                2 |           1 |
-- |       6 | Advanced Python   |                3 |           0 |

-- 5. Rewrite the member loan report using WITH (CTE).
-- Show members and their loan counts, including members with zero loans.
WITH MemberLoanStats AS (
    SELECT
        m.member_id,
        m.name,
        m.email,
        COUNT(l.loan_id) AS total_loans
    FROM members m
    LEFT JOIN loans l ON m.member_id = l.member_id
    GROUP BY m.member_id, m.name, m.email
)
SELECT *
FROM MemberLoanStats
ORDER BY total_loans DESC;
-- | member_id | name          | email             | total_loans |
-- +-----------+---------------+-------------------+-------------+
-- |         1 | Jane Doe      | jane@gmail.com    |           1 |
-- |         2 | Joe Smith     | joe@gmail.com     |           1 |
-- |         3 | John Wilson   | john@gmail.com    |           1 |
-- |         4 | Emily Brown   | emily@gmail.com   |           1 |
-- |         5 | Michael Davis | michael@gmail.com |           1 |
