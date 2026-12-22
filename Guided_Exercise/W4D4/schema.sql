CREATE DATABASE library_db;
USE library_db;

CREATE TABLE books (
    book_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    author VARCHAR(100) NOT NULL,
    isbn VARCHAR(20) NOT NULL UNIQUE,
    published_year INT,
    available_copies INT NOT NULL DEFAULT 1,

    CHECK (published_year IS NULL OR published_year > 0),
    CHECK (available_copies >= 0)
);

CREATE TABLE members (
    member_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(15),
    joined_date DATE NOT NULL,

    CHECK (CHAR_LENGTH(name) >= 2)
);
CREATE TABLE loans (
    loan_id INT AUTO_INCREMENT PRIMARY KEY,
    book_id INT NOT NULL,
    member_id INT NOT NULL,
    loan_date DATE NOT NULL,
    due_date DATE NOT NULL,
    return_date DATE,

    CONSTRAINT fk_loan_book
        FOREIGN KEY (book_id)
        REFERENCES books(book_id),

    CONSTRAINT fk_loan_member
        FOREIGN KEY (member_id)
        REFERENCES members(member_id),

    CHECK (due_date >= loan_date),
    CHECK (return_date IS NULL OR return_date >= loan_date)
);
INSERT INTO books (title, author, isbn, published_year, available_copies)
VALUES ('Python Basics', 'John', 'ISBN001', 2022, 5);

INSERT INTO books (title, author, isbn, published_year, available_copies)
VALUES ('Flask Guide', 'David', 'ISBN001', 2023, 3);
--ERROR 1062 (23000): Duplicate entry 'ISBN001' for key 'books.isbn'
INSERT INTO books (title, author, isbn, published_year, available_copies)
VALUES ('Java Basics', 'Robert', 'ISBN002', 2020, -5);
--ERROR 3819 (HY000): Check constraint 'books_chk_2' is violated.
INSERT INTO loans (book_id, member_id, loan_date, due_date)
VALUES (999, 1, '2026-12-13', '2026-12-20');
--ERROR 1452 (23000): Cannot add or update a child row: a foreign key constraint fails (`library_db`.`loans`, CONSTRAINT `fk_loan_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`book_id`))
INSERT INTO members (name, email, joined_date)
VALUES (NULL, 'test@gmail.com', '2026-12-13');
--ERROR 1048 (23000): Column 'name' cannot be null
INSERT INTO members (name, email, phone, joined_date)
VALUES
('Arun Kumar', 'arun@gmail.com', '9876543210', '2026-12-01'),
('Meera Nair', 'meera@gmail.com', '9876543211', '2026-12-02'),
('Rahul Das', 'rahul@gmail.com', '9876543212', '2026-12-03');
INSERT INTO loans (book_id, member_id, loan_date, due_date)
VALUES (1, 1, '2026-12-13', '2026-12-20');