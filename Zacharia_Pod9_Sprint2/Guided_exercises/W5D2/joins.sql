-- W5D2: INNER JOIN, LEFT JOIN ... IS NULL, Self Join & Four-Table Report
USE library_db;

-- Ensure at least one author has 2+ books so the self-join returns a match
INSERT IGNORE INTO books (isbn, title, author, published_year, total_copies, available_copies)
VALUES ('978-0-13-449416-6', 'Clean Architecture', 'Robert C. Martin', 2017, 3, 3);

-- Create a 4th table (fine_payments) linked to loans for the four-table report
CREATE TABLE IF NOT EXISTS fine_payments (
    payment_id     INT AUTO_INCREMENT PRIMARY KEY,
    loan_id        INT           NOT NULL,
    paid_amount    DECIMAL(8, 2) NOT NULL,
    payment_method VARCHAR(30)   NOT NULL DEFAULT 'card',
    paid_at        DATE          NOT NULL DEFAULT (CURRENT_DATE),

    CONSTRAINT fk_fine_payments_loan
        FOREIGN KEY (loan_id) REFERENCES loans (loan_id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT chk_fine_payments_amount CHECK (paid_amount > 0.00)
) ENGINE=InnoDB;

-- Seed sample payments idempotently
INSERT INTO fine_payments (loan_id, paid_amount, payment_method, paid_at)
SELECT l.loan_id, 4.00, 'card', '2026-11-29'
FROM loans l
WHERE l.loan_id = 2
  AND NOT EXISTS (SELECT 1 FROM fine_payments fp WHERE fp.loan_id = l.loan_id);

INSERT INTO fine_payments (loan_id, paid_amount, payment_method, paid_at)
SELECT l.loan_id, 1.50, 'upi', '2026-12-20'
FROM loans l
WHERE l.loan_id = 4
  AND NOT EXISTS (SELECT 1 FROM fine_payments fp WHERE fp.loan_id = l.loan_id);

-- ============================================================
-- 1. INNER JOIN: List every loan with member and book details
-- ============================================================
SELECT
    l.loan_id,
    m.member_id,
    m.full_name       AS member_name,
    m.email           AS member_email,
    b.book_id,
    b.isbn,
    b.title           AS book_title,
    b.author          AS book_author,
    l.loan_date,
    l.due_date,
    l.return_date,
    l.fine_amount
FROM loans l
INNER JOIN members m ON l.member_id = m.member_id
INNER JOIN books b   ON l.book_id = b.book_id
ORDER BY l.loan_id ASC;

-- ============================================================
-- 2. LEFT JOIN ... IS NULL: Find members without any loans
-- ============================================================
SELECT
    m.member_id,
    m.full_name,
    m.email,
    m.membership_type,
    m.status,
    m.joined_at
FROM members m
LEFT JOIN loans l ON m.member_id = l.member_id
WHERE l.loan_id IS NULL
ORDER BY m.member_id ASC;

-- ============================================================
-- 3. SELF JOIN: Find pairs of books written by the same author
-- ============================================================
SELECT
    b1.author,
    b1.book_id AS first_book_id,
    b1.title   AS first_title,
    b1.published_year AS first_year,
    b2.book_id AS second_book_id,
    b2.title   AS second_title,
    b2.published_year AS second_year
FROM books b1
INNER JOIN books b2
    ON b1.author = b2.author
   AND b1.book_id < b2.book_id
ORDER BY b1.author ASC, b1.book_id ASC;

-- ============================================================
-- 4. FOUR-TABLE REPORT: loans + members + books + fine_payments
-- Summarizes each loan, borrower, book, fine assessed, total paid,
-- and remaining balance.
-- ============================================================
SELECT
    l.loan_id,
    m.full_name                              AS member_name,
    m.membership_type,
    b.title                                  AS book_title,
    b.author,
    l.loan_date,
    l.due_date,
    l.return_date,
    l.fine_amount                            AS fine_assessed,
    COALESCE(SUM(fp.paid_amount), 0.00)      AS total_paid,
    l.fine_amount - COALESCE(SUM(fp.paid_amount), 0.00) AS balance_due,
    COALESCE(MAX(fp.payment_method), 'none') AS last_payment_method
FROM loans l
INNER JOIN members m       ON l.member_id = m.member_id
INNER JOIN books b         ON l.book_id = b.book_id
LEFT JOIN fine_payments fp ON l.loan_id = fp.loan_id
GROUP BY
    l.loan_id,
    m.full_name,
    m.membership_type,
    b.title,
    b.author,
    l.loan_date,
    l.due_date,
    l.return_date,
    l.fine_amount
ORDER BY l.loan_id ASC;
