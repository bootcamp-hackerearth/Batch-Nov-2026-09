--T-14
USE library_db;

INSERT INTO books
(title, author, isbn, published_year, available_copies)
VALUES
('Python Basics', 'John Smith', 'ISBN101', 2022, 5),
('Flask Development', 'David Miller', 'ISBN102', 2023, 3),
('Java Programming', 'Robert Martin', 'ISBN103', 2020, 4),
('SQL for Beginners', 'James Brown', 'ISBN104', 2021, 6),
('Web Development', 'Sarah Wilson', 'ISBN105', 2024, 2);

INSERT INTO members
(name, email, phone, joined_date)
VALUES
('Jane Doe', 'jane@gmail.com', '9876543210', '2026-12-01'),
('Joe Smith', 'joe@gmail.com', '9876543211', '2026-12-02'),
('John Wilson', 'john@gmail.com', '9876543212', '2026-12-03'),
('Emily Brown', 'emily@gmail.com', '9876543213', '2026-12-04'),
('Michael Davis', 'michael@gmail.com', '9876543214', '2026-12-05');

INSERT INTO loans
(book_id, member_id, loan_date, due_date, return_date)
VALUES
(1, 1, '2026-12-06', '2026-12-13', NULL),
(2, 2, '2026-12-07', '2026-12-14', NULL),
(3, 3, '2026-12-08', '2026-12-15', NULL),
(4, 4, '2026-12-09', '2026-12-16', '2026-12-12'),
(5, 5, '2026-12-10', '2026-12-17', NULL);

--SELECT
select * from books; --1
-- +---------+-------------------+---------------+---------+----------------+------------------+
-- | book_id | title             | author        | isbn    | published_year | available_copies |
-- +---------+-------------------+---------------+---------+----------------+------------------+
-- |       1 | Python Basics     | John Smith    | ISBN101 |           2022 |                5 |
-- |       2 | Flask Development | David Miller  | ISBN102 |           2023 |                3 |
-- |       3 | Java Programming  | Robert Martin | ISBN103 |           2020 |                4 |
-- |       4 | SQL for Beginners | James Brown   | ISBN104 |           2021 |                6 |
-- |       5 | Web Development   | Sarah Wilson  | ISBN105 |           2024 |                2 |

select title from books where available_copies>3; --2
-- +-------------------+
-- | title             |
-- +-------------------+
-- | Python Basics     |
-- | Java Programming  |
-- | SQL for Beginners |

 select * from loans; --3
-- +---------+---------+-----------+------------+------------+-------------+
-- | loan_id | book_id | member_id | loan_date  | due_date   | return_date |
-- +---------+---------+-----------+------------+------------+-------------+
-- |       1 |       1 |         1 | 2026-12-06 | 2026-12-13 | NULL        |
-- |       2 |       2 |         2 | 2026-12-07 | 2026-12-14 | NULL        |
-- |       3 |       3 |         3 | 2026-12-08 | 2026-12-15 | NULL        |
-- |       4 |       4 |         4 | 2026-12-09 | 2026-12-16 | 2026-12-12  |
-- |       5 |       5 |         5 | 2026-12-10 | 2026-12-17 | NULL        |

select l.loan_id, b.title from loans l join books b on l.book_id=b.book_id; --4
+---------+-------------------+
| loan_id | title             |
+---------+-------------------+
|       1 | Python Basics     |
|       2 | Flask Development |
|       3 | Java Programming  |
|       4 | SQL for Beginners |
|       5 | Web Development   |

select l.loan_id, b.title,m.name from loans l join books b join members m on l.book_id=b.book_id and 
m.member_id=l.member_id;  --5
+---------+-------------------+---------------+
| loan_id | title             | name          |
+---------+-------------------+---------------+
|       1 | Python Basics     | Jane Doe      |
|       2 | Flask Development | Joe Smith     |
|       3 | Java Programming  | John Wilson   |
|       4 | SQL for Beginners | Emily Brown   |
|       5 | Web Development   | Michael Davis |

SELECT b.book_id,b.title FROM books b LEFT JOIN loans l ON b.book_id = l.book_id
WHERE l.loan_id IS NULL; --6
-- Empty set (0.00 sec)

select name from members where name like 'J%'; --7
-- +-------------+
-- | name        |
-- +-------------+
-- | Jane Doe    |
-- | Joe Smith   |
-- | John Wilson |

select * from loans where due_date between '2026-12-11' and '2026-12-15'; ---8
-- +---------+---------+-----------+------------+------------+-------------+
-- | loan_id | book_id | member_id | loan_date  | due_date   | return_date |
-- +---------+---------+-----------+------------+------------+-------------+
-- |       1 |       1 |         1 | 2026-12-06 | 2026-12-13 | NULL        |
-- |       2 |       2 |         2 | 2026-12-07 | 2026-12-14 | NULL        |
-- |       3 |       3 |         3 | 2026-12-08 | 2026-12-15 | NULL        |

select * from loans where return_date is not null; --9
-- +---------+---------+-----------+------------+------------+-------------+
-- | loan_id | book_id | member_id | loan_date  | due_date   | return_date |
-- +---------+---------+-----------+------------+------------+-------------+
-- |       4 |       4 |         4 | 2026-12-09 | 2026-12-16 | 2026-12-12  |

SELECT * FROM books ORDER BY title ASC; ---10
-- +---------+-------------------+---------------+---------+----------------+------------------+
-- | book_id | title             | author        | isbn    | published_year | available_copies |
-- +---------+-------------------+---------------+---------+----------------+------------------+
-- |       2 | Flask Development | David Miller  | ISBN102 |           2023 |                3 |
-- |       3 | Java Programming  | Robert Martin | ISBN103 |           2020 |                4 |
-- |       1 | Python Basics     | John Smith    | ISBN101 |           2022 |                5 |
-- |       4 | SQL for Beginners | James Brown   | ISBN104 |           2021 |                6 |
-- |       5 | Web Development   | Sarah Wilson  | ISBN105 |           2024 |                2 |

--TRANSACTION
SELECT * FROM books WHERE book_id = 2;
+---------+-------------------+--------------+---------+----------------+------------------+
| book_id | title             | author       | isbn    | published_year | available_copies |
+---------+-------------------+--------------+---------+----------------+------------------+
|       2 | Flask Development | David Miller | ISBN102 |           2023 |                3 |

SELECT * FROM loans WHERE book_id = 2;
+---------+---------+-----------+------------+------------+-------------+
| loan_id | book_id | member_id | loan_date  | due_date   | return_date |
+---------+---------+-----------+------------+------------+-------------+
|       2 |       2 |         2 | 2026-12-07 | 2026-12-14 | NULL        |

START TRANSACTION;
--Query OK, 0 rows affected (0.00 sec)

INSERT INTO loans (book_id, member_id, loan_date, due_date, return_date)
    -> VALUES (2, 1, '2026-12-14', '2026-12-21', NULL);
--Query OK, 1 row affected (0.00 sec)

UPDATE books SET available_copies = available_copies - 1
    -> WHERE book_id = 2 AND available_copies > 0;
-- Query OK, 1 row affected (0.00 sec)
-- Rows matched: 1  Changed: 1  Warnings: 0

SELECT * FROM books WHERE book_id = 2;
-- +---------+-------------------+--------------+---------+----------------+------------------+
-- | book_id | title             | author       | isbn    | published_year | available_copies |
-- +---------+-------------------+--------------+---------+----------------+------------------+
-- |       2 | Flask Development | David Miller | ISBN102 |           2023 |                2 |

SELECT * FROM loans where boo_id=2;
--ERROR 1054 (42S22): Unknown column 'boo_id' in 'where clause'
SELECT * FROM loans where book_id=2;
-- +---------+---------+-----------+------------+------------+-------------+
-- | loan_id | book_id | member_id | loan_date  | due_date   | return_date |
-- +---------+---------+-----------+------------+------------+-------------+
-- |       2 |       2 |         2 | 2026-12-07 | 2026-12-14 | NULL        |
-- |       6 |       2 |         1 | 2026-12-14 | 2026-12-21 | NULL        |

INSERT INTO loans (book_id, member_id, loan_date, due_date)
    -> VALUES (999, 1, '2026-12-14', '2026-12-21');
--ERROR 1452 (23000): Cannot add or update a child row: a foreign key constraint fails (`library_db`.`loans`, CONSTRAINT `fk_loan_book` FOREIGN KEY (`book_id`) REFERENCES `books` (`book_id`))
ROLLBACK;
--Query OK, 0 rows affected (0.04 sec)

SELECT * FROM loans where book_id=2;
-- +---------+---------+-----------+------------+------------+-------------+
-- | loan_id | book_id | member_id | loan_date  | due_date   | return_date |
-- +---------+---------+-----------+------------+------------+-------------+
-- |       2 |       2 |         2 | 2026-12-07 | 2026-12-14 | NULL        |

SELECT * FROM books where book_id=2;
-- +---------+-------------------+--------------+---------+----------------+------------------+
-- | book_id | title             | author       | isbn    | published_year | available_copies |
-- +---------+-------------------+--------------+---------+----------------+------------------+
-- |       2 | Flask Development | David Miller | ISBN102 |           2023 |                3 |

