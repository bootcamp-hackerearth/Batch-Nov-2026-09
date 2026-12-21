-- W4D4: Library Database Schema (MySQL 8.0+)
-- Creates library_db with books, members, and loans tables,
-- primary/foreign keys, UNIQUE constraints, and CHECK constraints.

CREATE DATABASE IF NOT EXISTS library_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE library_db;

-- Drop in reverse dependency order for clean re-runs
DROP TABLE IF EXISTS loans;
DROP TABLE IF EXISTS members;
DROP TABLE IF EXISTS books;

-- 1. Books table
CREATE TABLE books (
    book_id          INT AUTO_INCREMENT PRIMARY KEY,
    isbn             VARCHAR(20)  NOT NULL,
    title            VARCHAR(200) NOT NULL,
    author           VARCHAR(150) NOT NULL,
    published_year   INT          NOT NULL,
    total_copies     INT          NOT NULL DEFAULT 1,
    available_copies INT          NOT NULL DEFAULT 1,
    created_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_books_isbn UNIQUE (isbn),
    CONSTRAINT chk_books_year CHECK (published_year BETWEEN 1450 AND 2100),
    CONSTRAINT chk_books_total_copies CHECK (total_copies >= 0),
    CONSTRAINT chk_books_available_copies CHECK (available_copies >= 0 AND available_copies <= total_copies)
) ENGINE=InnoDB;

-- 2. Members table
CREATE TABLE members (
    member_id       INT AUTO_INCREMENT PRIMARY KEY,
    full_name       VARCHAR(120) NOT NULL,
    email           VARCHAR(150) NOT NULL,
    membership_type VARCHAR(20)  NOT NULL DEFAULT 'standard',
    status          VARCHAR(20)  NOT NULL DEFAULT 'active',
    joined_at       DATE         NOT NULL DEFAULT (CURRENT_DATE),

    CONSTRAINT uq_members_email UNIQUE (email),
    CONSTRAINT chk_members_email_format CHECK (email LIKE '%_@_%._%'),
    CONSTRAINT chk_members_type CHECK (membership_type IN ('standard', 'premium', 'student')),
    CONSTRAINT chk_members_status CHECK (status IN ('active', 'suspended', 'expired'))
) ENGINE=InnoDB;

-- 3. Loans table
CREATE TABLE loans (
    loan_id     INT AUTO_INCREMENT PRIMARY KEY,
    book_id     INT           NOT NULL,
    member_id   INT           NOT NULL,
    loan_date   DATE          NOT NULL DEFAULT (CURRENT_DATE),
    due_date    DATE          NOT NULL,
    return_date DATE          NULL,
    fine_amount DECIMAL(8, 2) NOT NULL DEFAULT 0.00,

    CONSTRAINT fk_loans_book
        FOREIGN KEY (book_id) REFERENCES books (book_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT fk_loans_member
        FOREIGN KEY (member_id) REFERENCES members (member_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT uq_loans_book_member_date UNIQUE (book_id, member_id, loan_date),
    CONSTRAINT chk_loans_due_date CHECK (due_date >= loan_date),
    CONSTRAINT chk_loans_return_date CHECK (return_date IS NULL OR return_date >= loan_date),
    CONSTRAINT chk_loans_fine_non_negative CHECK (fine_amount >= 0.00)
) ENGINE=InnoDB;
