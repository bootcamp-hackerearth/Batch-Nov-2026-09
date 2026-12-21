-- W4D5: 10 SELECT Queries on library_db
USE library_db;

-- Q1: List all books currently available for borrowing, newest first
SELECT book_id, isbn, title, author, published_year, available_copies
FROM books
WHERE available_copies > 0
ORDER BY published_year DESC, title ASC;

-- Q2: Active (unreturned) loans with member name and book title (INNER JOIN)
SELECT l.loan_id, m.full_name, b.title, l.loan_date, l.due_date
FROM loans l
INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b   ON l.book_id = b.book_id
WHERE l.return_date IS NULL
ORDER BY l.due_date ASC;

-- Q3: Loan count per member, including members with zero loans (LEFT JOIN + GROUP BY)
SELECT m.member_id, m.full_name, m.membership_type, COUNT(l.loan_id) AS total_loans
FROM members m
LEFT JOIN loans l ON m.member_id = l.member_id
GROUP BY m.member_id, m.full_name, m.membership_type
ORDER BY total_loans DESC, m.full_name ASC;

-- Q4: Books borrowed more than once (GROUP BY + HAVING)
SELECT b.book_id, b.title, COUNT(l.loan_id) AS times_borrowed
FROM books b
INNER JOIN loans l ON b.book_id = l.book_id
GROUP BY b.book_id, b.title
HAVING COUNT(l.loan_id) > 1
ORDER BY times_borrowed DESC;

-- Q5: Total and average fine per member for members with positive fines (SUM, AVG, HAVING)
SELECT m.member_id, m.full_name,
       SUM(l.fine_amount) AS total_fines,
       ROUND(AVG(l.fine_amount), 2) AS avg_fine
FROM members m
INNER JOIN loans l ON m.member_id = l.member_id
GROUP BY m.member_id, m.full_name
HAVING SUM(l.fine_amount) > 0
ORDER BY total_fines DESC;

-- Q6: Overdue unreturned loans as of today
SELECT l.loan_id, m.full_name, m.email, b.title, l.due_date,
       DATEDIFF(CURRENT_DATE, l.due_date) AS days_overdue
FROM loans l
INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b   ON l.book_id = b.book_id
WHERE l.return_date IS NULL
  AND l.due_date < CURRENT_DATE
ORDER BY days_overdue DESC;

-- Q7: Members who have borrowed at least one book published before 2000 (Correlated subquery)
SELECT m.member_id, m.full_name, m.email
FROM members m
WHERE EXISTS (
    SELECT 1
    FROM loans l
    INNER JOIN books b ON l.book_id = b.book_id
    WHERE l.member_id = m.member_id
      AND b.published_year < 2000
);

-- Q8: Books with available copies below the overall average (Scalar subquery)
SELECT book_id, title, available_copies, total_copies
FROM books
WHERE available_copies < (
    SELECT AVG(available_copies) FROM books
)
ORDER BY available_copies ASC;

-- Q9: Pairs of active members sharing the same membership_type (Self-join)
SELECT m1.full_name AS member_one,
       m2.full_name AS member_two,
       m1.membership_type
FROM members m1
INNER JOIN members m2
    ON m1.membership_type = m2.membership_type
   AND m1.member_id < m2.member_id
WHERE m1.status = 'active' AND m2.status = 'active';

-- Q10: Member borrowing & fine summary using a CTE (WITH)
WITH member_stats AS (
    SELECT member_id,
           COUNT(*) AS total_loans,
           SUM(CASE WHEN return_date IS NULL THEN 1 ELSE 0 END) AS active_loans,
           COALESCE(SUM(fine_amount), 0.00) AS total_fines
    FROM loans
    GROUP BY member_id
)
SELECT m.member_id, m.full_name, m.membership_type,
       COALESCE(ms.total_loans, 0) AS total_loans,
       COALESCE(ms.active_loans, 0) AS active_loans,
       COALESCE(ms.total_fines, 0.00) AS total_fines
FROM members m
LEFT JOIN member_stats ms ON m.member_id = ms.member_id
ORDER BY total_loans DESC, m.member_id ASC;
