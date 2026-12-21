-- W4D5: Loan Transaction with Forced Error, ROLLBACK, and Verification
USE library_db;

-- ============================================================
-- 1. CAPTURE "BEFORE" STATE
-- ============================================================
SELECT 'BEFORE' AS stage, book_id, title, available_copies
FROM books
WHERE book_id = 1;

SELECT 'BEFORE' AS stage, COUNT(*) AS total_loans
FROM loans;

-- ============================================================
-- 2. STORED PROCEDURE: Loan transaction that forces an error & rolls back
-- ============================================================
DROP PROCEDURE IF EXISTS sp_demo_loan_rollback;

DELIMITER $$
CREATE PROCEDURE sp_demo_loan_rollback()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SELECT 'ERROR CAUGHT -> TRANSACTION ROLLED BACK' AS tx_status;
    END;

    START TRANSACTION;

    -- Step A: Decrement available copies for book_id = 1
    UPDATE books
    SET available_copies = available_copies - 1
    WHERE book_id = 1 AND available_copies > 0;

    SAVEPOINT after_book_decrement;

    -- Step B: Forced error (e.g., invalid business rule / simulated failure)
    SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Forced error during loan creation';

    -- Step C: Unreachable insert because of forced error above
    INSERT INTO loans (book_id, member_id, loan_date, due_date)
    VALUES (1, 2, CURRENT_DATE, DATE_ADD(CURRENT_DATE, INTERVAL 14 DAY));

    COMMIT;
END$$
DELIMITER ;

CALL sp_demo_loan_rollback();

-- ============================================================
-- 3. CAPTURE "AFTER" STATE (must match BEFORE state)
-- ============================================================
SELECT 'AFTER' AS stage, book_id, title, available_copies
FROM books
WHERE book_id = 1;

SELECT 'AFTER' AS stage, COUNT(*) AS total_loans
FROM loans;

-- Clean up demo procedure
DROP PROCEDURE IF EXISTS sp_demo_loan_rollback;
