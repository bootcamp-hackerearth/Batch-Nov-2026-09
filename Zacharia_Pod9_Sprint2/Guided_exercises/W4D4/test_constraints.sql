-- W4D4: Valid seed inserts & invalid insert tests for UNIQUE, CHECK, and FK constraints
USE library_db;

-- ============================================================
-- 1. VALID INSERTS (should succeed)
-- ============================================================
INSERT INTO books (isbn, title, author, published_year, total_copies, available_copies)
VALUES
    ('978-0-13-110362-7', 'The C Programming Language', 'Kernighan & Ritchie', 1988, 5, 5),
    ('978-0-201-63361-0', 'Design Patterns', 'Gamma et al.', 1994, 3, 2);

INSERT INTO members (full_name, email, membership_type, status)
VALUES
    ('Alice Johnson', 'alice@example.com', 'premium', 'active'),
    ('Bob Smith', 'bob@example.com', 'standard', 'active');

INSERT INTO loans (book_id, member_id, loan_date, due_date, fine_amount)
VALUES
    (2, 1, '2026-12-01', '2026-12-15', 0.00);

-- ============================================================
-- 2. INVALID INSERTS (each should fail with constraint error)
-- Run one at a time in MySQL Workbench or mysql CLI to observe errors.
-- ============================================================

-- [FAIL: UNIQUE] Duplicate ISBN (Error 1062: Duplicate entry for 'uq_books_isbn')
-- INSERT INTO books (isbn, title, author, published_year, total_copies, available_copies)
-- VALUES ('978-0-13-110362-7', 'Duplicate ISBN Book', 'Someone', 2020, 2, 2);

-- [FAIL: CHECK] available_copies > total_copies (Error 3819: Check constraint 'chk_books_available_copies' is violated)
-- INSERT INTO books (isbn, title, author, published_year, total_copies, available_copies)
-- VALUES ('978-1-11-111111-1', 'Bad Copies Book', 'Author', 2020, 2, 5);

-- [FAIL: CHECK] published_year out of range (Error 3819: Check constraint 'chk_books_year' is violated)
-- INSERT INTO books (isbn, title, author, published_year, total_copies, available_copies)
-- VALUES ('978-2-22-222222-2', 'Ancient Scroll', 'Author', 1200, 1, 1);

-- [FAIL: UNIQUE] Duplicate member email (Error 1062: Duplicate entry for 'uq_members_email')
-- INSERT INTO members (full_name, email, membership_type)
-- VALUES ('Alice Clone', 'alice@example.com', 'student');

-- [FAIL: CHECK] Invalid membership_type (Error 3819: Check constraint 'chk_members_type' is violated)
-- INSERT INTO members (full_name, email, membership_type)
-- VALUES ('Charlie', 'charlie@example.com', 'vip');

-- [FAIL: CHECK] due_date earlier than loan_date (Error 3819: Check constraint 'chk_loans_due_date' is violated)
-- INSERT INTO loans (book_id, member_id, loan_date, due_date)
-- VALUES (1, 1, '2026-12-10', '2026-12-05');

-- [FAIL: CHECK] Negative fine_amount (Error 3819: Check constraint 'chk_loans_fine_non_negative' is violated)
-- INSERT INTO loans (book_id, member_id, loan_date, due_date, fine_amount)
-- VALUES (1, 2, '2026-12-10', '2026-12-20', -5.00);

-- [FAIL: FOREIGN KEY] Non-existent book_id (Error 1452: Cannot add or update a child row)
-- INSERT INTO loans (book_id, member_id, loan_date, due_date)
-- VALUES (9999, 1, '2026-12-10', '2026-12-20');
