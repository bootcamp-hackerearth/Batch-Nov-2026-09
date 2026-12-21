-- W5D3: Scalar Subqueries, EXISTS, Correlated Subqueries & CTEs (WITH)
USE library_db;

-- ============================================================
-- 1. SCALAR SUBQUERY: Books borrowed more than the average
--    Compares each book's loan count against the average loans per borrowed book.
-- ============================================================
SELECT
    b.book_id,
    b.title,
    b.author,
    COUNT(l.loan_id) AS borrow_count
FROM books b
INNER JOIN loans l ON b.book_id = l.book_id
GROUP BY b.book_id, b.title, b.author
HAVING COUNT(l.loan_id) > (
    SELECT AVG(book_loan_count)
    FROM (
        SELECT COUNT(*) AS book_loan_count
        FROM loans
        GROUP BY book_id
    ) AS per_book_counts
)
ORDER BY borrow_count DESC, b.title ASC;

-- ============================================================
-- 2. EXISTS: Find members with at least one active (unreturned) loan
-- ============================================================
SELECT
    m.member_id,
    m.full_name,
    m.email,
    m.membership_type
FROM members m
WHERE EXISTS (
    SELECT 1
    FROM loans l
    WHERE l.member_id = m.member_id
      AND l.return_date IS NULL
)
ORDER BY m.member_id ASC;

-- ============================================================
-- 3. CORRELATED SUBQUERY: Find each member's latest loan
--    Uses a correlated subquery on loan_date (with loan_id tie-breaker).
-- ============================================================
SELECT
    m.member_id,
    m.full_name,
    l.loan_id,
    b.title AS book_title,
    l.loan_date,
    l.due_date,
    l.return_date
FROM loans l
INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b   ON l.book_id = b.book_id
WHERE l.loan_id = (
    SELECT l2.loan_id
    FROM loans l2
    WHERE l2.member_id = l.member_id
    ORDER BY l2.loan_date DESC, l2.loan_id DESC
    LIMIT 1
)
ORDER BY m.member_id ASC;

-- ============================================================
-- 4. WITH (CTE) REWRITE #1: Books borrowed more than average
--    Rewrites Query 1 using readable CTEs instead of nested inline views.
-- ============================================================
WITH book_borrows AS (
    SELECT
        b.book_id,
        b.title,
        b.author,
        COUNT(l.loan_id) AS borrow_count
    FROM books b
    INNER JOIN loans l ON b.book_id = l.book_id
    GROUP BY b.book_id, b.title, b.author
),
average_borrows AS (
    SELECT AVG(borrow_count) AS avg_count
    FROM book_borrows
)
SELECT
    bb.book_id,
    bb.title,
    bb.author,
    bb.borrow_count,
    ROUND(ab.avg_count, 2) AS avg_borrow_count
FROM book_borrows bb
CROSS JOIN average_borrows ab
WHERE bb.borrow_count > ab.avg_count
ORDER BY bb.borrow_count DESC, bb.title ASC;

-- ============================================================
-- 5. WITH (CTE) REWRITE #2: Each member's latest loan + active loan summary
--    Rewrites Query 3 using a CTE with ROW_NUMBER() and member loan totals.
-- ============================================================
WITH ranked_loans AS (
    SELECT
        l.loan_id,
        l.member_id,
        l.book_id,
        l.loan_date,
        l.due_date,
        l.return_date,
        ROW_NUMBER() OVER (
            PARTITION BY l.member_id
            ORDER BY l.loan_date DESC, l.loan_id DESC
        ) AS rn
    FROM loans l
),
member_active_counts AS (
    SELECT
        member_id,
        COUNT(*) AS active_loans
    FROM loans
    WHERE return_date IS NULL
    GROUP BY member_id
)
SELECT
    m.member_id,
    m.full_name,
    rl.loan_id AS latest_loan_id,
    b.title    AS latest_book_title,
    rl.loan_date AS latest_loan_date,
    rl.due_date  AS latest_due_date,
    COALESCE(mac.active_loans, 0) AS active_loans
FROM ranked_loans rl
INNER JOIN members m ON rl.member_id = m.member_id
INNER JOIN books b   ON rl.book_id = b.book_id
LEFT JOIN member_active_counts mac ON m.member_id = mac.member_id
WHERE rl.rn = 1
ORDER BY m.member_id ASC;
