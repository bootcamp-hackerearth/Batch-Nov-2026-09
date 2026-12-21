-- W5D1: 10 Documented Aggregate, GROUP BY/HAVING, and CASE Queries on library_db
USE library_db;

-- ============================================================
-- Query 1: Overall catalog & membership counts
-- Counts total book titles, total/available copies, and active/total members.
-- ============================================================
SELECT
    (SELECT COUNT(*) FROM books) AS total_book_titles,
    (SELECT COALESCE(SUM(total_copies), 0) FROM books) AS total_book_copies,
    (SELECT COALESCE(SUM(available_copies), 0) FROM books) AS available_book_copies,
    (SELECT COUNT(*) FROM members) AS total_members,
    (SELECT COUNT(*) FROM members WHERE status = 'active') AS active_members;

-- ============================================================
-- Query 2: Overall loan statistics
-- Computes total loans, returned vs unreturned counts, and fine aggregates.
-- ============================================================
SELECT
    COUNT(*) AS total_loans,
    COUNT(return_date) AS returned_loans,
    COUNT(*) - COUNT(return_date) AS active_loans,
    COALESCE(SUM(fine_amount), 0.00) AS total_fines,
    ROUND(COALESCE(AVG(fine_amount), 0.00), 2) AS avg_fine,
    COALESCE(MAX(fine_amount), 0.00) AS max_fine,
    COALESCE(MIN(fine_amount), 0.00) AS min_fine
FROM loans;

-- ============================================================
-- Query 3: Group books by author
-- Shows number of titles, total copies, and available copies per author.
-- ============================================================
SELECT
    author,
    COUNT(*) AS title_count,
    SUM(total_copies) AS total_copies,
    SUM(available_copies) AS available_copies
FROM books
GROUP BY author
ORDER BY total_copies DESC, author ASC;

-- ============================================================
-- Query 4: Group books by author with HAVING (authors with copies currently out on loan)
-- Filters authors where at least one copy is currently borrowed.
-- ============================================================
SELECT
    author,
    COUNT(*) AS title_count,
    SUM(total_copies) AS total_copies,
    SUM(available_copies) AS available_copies,
    SUM(total_copies - available_copies) AS copies_on_loan
FROM books
GROUP BY author
HAVING SUM(total_copies - available_copies) > 0
ORDER BY copies_on_loan DESC;

-- ============================================================
-- Query 5: Group members by loan count with HAVING
-- Returns active/frequent borrowers who have at least 2 loans.
-- ============================================================
SELECT
    m.member_id,
    m.full_name,
    m.membership_type,
    COUNT(l.loan_id) AS loan_count
FROM members m
INNER JOIN loans l ON m.member_id = l.member_id
GROUP BY m.member_id, m.full_name, m.membership_type
HAVING COUNT(l.loan_id) >= 2
ORDER BY loan_count DESC, m.full_name ASC;

-- ============================================================
-- Query 6: Group by membership_type with HAVING
-- Summarizes members, loans, and fines per membership tier.
-- ============================================================
SELECT
    m.membership_type,
    COUNT(DISTINCT m.member_id) AS member_count,
    COUNT(l.loan_id) AS total_loans,
    COALESCE(SUM(l.fine_amount), 0.00) AS total_fines
FROM members m
LEFT JOIN loans l ON m.member_id = l.member_id
GROUP BY m.membership_type
HAVING COUNT(DISTINCT m.member_id) >= 1
ORDER BY total_loans DESC;

-- ============================================================
-- Query 7: Classify each loan with CASE ('returned', 'on time', 'overdue')
-- Evaluates return_date and due_date against CURRENT_DATE.
-- ============================================================
SELECT
    l.loan_id,
    m.full_name,
    b.title,
    l.loan_date,
    l.due_date,
    l.return_date,
    CASE
        WHEN l.return_date IS NOT NULL THEN 'returned'
        WHEN l.due_date < CURRENT_DATE THEN 'overdue'
        ELSE 'on time'
    END AS loan_status
FROM loans l
INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b   ON l.book_id = b.book_id
ORDER BY l.loan_id ASC;

-- ============================================================
-- Query 8: Count loans by CASE classification
-- Aggregates how many loans fall into each status bucket.
-- ============================================================
SELECT
    CASE
        WHEN return_date IS NOT NULL THEN 'returned'
        WHEN due_date < CURRENT_DATE THEN 'overdue'
        ELSE 'on time'
    END AS loan_status,
    COUNT(*) AS loan_count,
    COALESCE(SUM(fine_amount), 0.00) AS total_fines
FROM loans
GROUP BY loan_status
ORDER BY loan_count DESC;

-- ============================================================
-- Query 9: Per-member breakdown using conditional CASE aggregation
-- Shows returned, on time, and overdue loan counts for each member.
-- ============================================================
SELECT
    m.member_id,
    m.full_name,
    COUNT(l.loan_id) AS total_loans,
    SUM(CASE WHEN l.return_date IS NOT NULL THEN 1 ELSE 0 END) AS returned_count,
    SUM(CASE WHEN l.return_date IS NULL AND l.due_date >= CURRENT_DATE THEN 1 ELSE 0 END) AS on_time_count,
    SUM(CASE WHEN l.return_date IS NULL AND l.due_date < CURRENT_DATE THEN 1 ELSE 0 END) AS overdue_count
FROM members m
LEFT JOIN loans l ON m.member_id = l.member_id
GROUP BY m.member_id, m.full_name
ORDER BY total_loans DESC, m.member_id ASC;

-- ============================================================
-- Query 10: Monthly loan volume and fine averages with HAVING
-- Groups loans by YYYY-MM and filters months with at least 1 loan.
-- ============================================================
SELECT
    DATE_FORMAT(loan_date, '%Y-%m') AS loan_month,
    COUNT(*) AS loans_issued,
    SUM(CASE WHEN return_date IS NOT NULL THEN 1 ELSE 0 END) AS loans_returned,
    COALESCE(SUM(fine_amount), 0.00) AS total_fines,
    ROUND(COALESCE(AVG(fine_amount), 0.00), 2) AS avg_fine
FROM loans
GROUP BY DATE_FORMAT(loan_date, '%Y-%m')
HAVING COUNT(*) >= 1
ORDER BY loan_month ASC;
