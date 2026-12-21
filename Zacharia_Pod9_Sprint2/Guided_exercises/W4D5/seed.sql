-- W4D5: Seed data for library_db (books, members, loans)
USE library_db;

-- Clear existing rows in dependency order for idempotent re-runs
DELETE FROM loans;
DELETE FROM members;
DELETE FROM books;

ALTER TABLE books AUTO_INCREMENT = 1;
ALTER TABLE members AUTO_INCREMENT = 1;
ALTER TABLE loans AUTO_INCREMENT = 1;

-- 1. Books (6 rows)
INSERT INTO books (isbn, title, author, published_year, total_copies, available_copies)
VALUES
    ('978-0-13-110362-7', 'The C Programming Language', 'Kernighan & Ritchie', 1988, 5, 4),
    ('978-0-201-63361-0', 'Design Patterns', 'Gamma et al.', 1994, 3, 1),
    ('978-0-13-235088-4', 'Clean Code', 'Robert C. Martin', 2008, 4, 3),
    ('978-1-491-95035-7', 'Designing Data-Intensive Applications', 'Martin Kleppmann', 2017, 2, 1),
    ('978-0-596-51774-8', 'JavaScript: The Good Parts', 'Douglas Crockford', 2008, 2, 2),
    ('978-0-13-468599-1', 'Effective Java', 'Joshua Bloch', 2018, 3, 3);

-- 2. Members (5 rows)
INSERT INTO members (full_name, email, membership_type, status, joined_at)
VALUES
    ('Alice Johnson', 'alice@example.com', 'premium', 'active', '2025-01-15'),
    ('Bob Smith', 'bob@example.com', 'standard', 'active', '2025-03-10'),
    ('Charlie Brown', 'charlie@example.com', 'student', 'active', '2025-06-01'),
    ('Diana Prince', 'diana@example.com', 'premium', 'active', '2026-01-20'),
    ('Evan Wright', 'evan@example.com', 'standard', 'suspended', '2025-11-05');

-- 3. Loans (6 rows: returned, active, and overdue)
INSERT INTO loans (book_id, member_id, loan_date, due_date, return_date, fine_amount)
VALUES
    (1, 1, '2026-11-01', '2026-11-15', '2026-11-14', 0.00),
    (2, 1, '2026-11-10', '2026-11-24', '2026-11-28', 4.00),
    (2, 2, '2026-12-01', '2026-12-15', NULL, 3.00),
    (3, 3, '2026-12-05', '2026-12-19', NULL, 1.50),
    (4, 1, '2026-12-12', '2026-12-26', NULL, 0.00),
    (1, 4, '2026-12-15', '2026-12-29', NULL, 0.00);
