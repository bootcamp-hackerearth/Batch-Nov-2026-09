USE library_db;
-- 1
SELECT COUNT(*) AS total_books FROM books;
-- | total_books |
-- +-------------+
-- |           5 |

-- 2
SELECT COUNT(*) AS total_members FROM members;
-- +---------------+
-- | total_members |
-- +---------------+
-- |             5 |

-- 3. Calculate overall loan statistics
SELECT COUNT(*) AS total_loans,
    SUM(CASE WHEN return_date IS NOT NULL THEN 1 ELSE 0 END)
        AS returned_loans,
    SUM(CASE WHEN return_date IS NULL THEN 1 ELSE 0 END)
        AS active_loans
FROM loans;
-- | total_loans | returned_loans | active_loans |
-- +-------------+----------------+--------------+
-- |           5 |              1 |            4 |
-- +-------------+----------------+--------------+

 -- 4. Calculate total available copies for each author.
SELECT author, SUM(available_copies) AS total_available_copies
FROM books GROUP BY author
ORDER BY total_available_copies DESC;
-- | author        | total_available_copies |
-- +---------------+------------------------+
-- | James Brown   |                      6 |
-- | John Smith    |                      5 |
-- | Robert Martin |                      4 |
-- | David Miller  |                      3 |
-- | Sarah Wilson  |                      2 |

-- 5. Group books by author and count books written by each author.
SELECT author, COUNT(*) AS total_books FROM books
GROUP BY author HAVING COUNT(*) >= 1
ORDER BY total_books DESC;
-- | author        | total_books |
-- +---------------+-------------+
-- | John Smith    |           1 |
-- | David Miller  |           1 |
-- | Robert Martin |           1 |
-- | James Brown   |           1 |
-- | Sarah Wilson  |           1 |

-- 6. Group members by their loan count.
SELECT m.member_id, m.name, COUNT(l.loan_id) AS total_loans
FROM members m
LEFT JOIN loans l ON m.member_id = l.member_id
GROUP BY m.member_id, m.name
HAVING COUNT(l.loan_id) >= 1
ORDER BY total_loans DESC;
-- | member_id | name          | total_loans |
-- +-----------+---------------+-------------+
-- |         1 | Jane Doe      |           1 |
-- |         2 | Joe Smith     |           1 |
-- |         3 | John Wilson   |           1 |
-- |         4 | Emily Brown   |           1 |
-- |         5 | Michael Davis |           1 |

-- 7. Use CASE to classify each loan as Returned, Overdue, or On Time.
--    An unreturned loan is overdue when its due date has passed.
SELECT loan_id, book_id, member_id, loan_date,
due_date, return_date,
    CASE
        WHEN return_date IS NOT NULL THEN 'Returned'
        WHEN due_date < CURDATE() THEN 'Overdue'
        ELSE 'On Time'
    END AS loan_status
FROM loans;
-- | loan_id | book_id | member_id | loan_date  | due_date   | return_date | loan_status |
-- +---------+---------+-----------+------------+------------+-------------+-------------+
-- |       1 |       1 |         1 | 2026-12-06 | 2026-12-13 | NULL        | Overdue     |
-- |       2 |       2 |         2 | 2026-12-07 | 2026-12-14 | NULL        | Overdue     |
-- |       3 |       3 |         3 | 2026-12-08 | 2026-12-15 | NULL        | Overdue     |
-- |       4 |       4 |         4 | 2026-12-09 | 2026-12-16 | 2026-12-12  | Returned    |
-- |       5 |       5 |         5 | 2026-12-10 | 2026-12-17 | NULL        | Overdue   

-- 8. Count loans in each status category.
SELECT
    CASE
        WHEN return_date IS NOT NULL THEN 'Returned'
        WHEN due_date < CURDATE() THEN 'Overdue'
        ELSE 'On Time'
    END AS loan_status,
    COUNT(*) AS total_loans
FROM loans
GROUP BY loan_status;
-- | loan_status | total_loans |
-- +-------------+-------------+
-- | Overdue     |           4 |
-- | Returned    |           1 |

-- 9. Calculate book availability statistics.
SELECT
    COUNT(*) AS total_book_titles,
    SUM(available_copies) AS total_available_copies,
    SUM(CASE WHEN available_copies = 0 THEN 1 ELSE 0 END)
        AS unavailable_book_titles
FROM books;
-- | total_book_titles | total_available_copies | unavailable_book_titles |
-- +-------------------+------------------------+-------------------------+
-- |                 5 |                     20 |                       0 |

-- 10. Find members with more than one loan.
--     HAVING filters groups based on their loan count.
SELECT
    m.member_id,
    m.name,
    COUNT(l.loan_id) AS total_loans
FROM members m
INNER JOIN loans l ON m.member_id = l.member_id
GROUP BY m.member_id, m.name
HAVING COUNT(l.loan_id) > 1
ORDER BY total_loans DESC;
--Empty set (0.07 sec)