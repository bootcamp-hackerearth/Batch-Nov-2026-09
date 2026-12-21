
-- TASK 1: DATABASE AND MEMBER TABLE

-- Create the loyalty database
CREATE DATABASE IF NOT EXISTS loyalty_db;

-- Select the database
USE loyalty_db;

-- Create the member table
CREATE TABLE member (
    member_id CHAR(36) PRIMARY KEY,
    mobile_hash CHAR(64) NOT NULL UNIQUE,
    email_hash TEXT,
    tier VARCHAR(20) DEFAULT 'Silver',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Verify member table structure
DESCRIBE member;

-- View complete member table definition
SHOW CREATE TABLE member;


-- TASK 2: POINTS LEDGER AND COUPON TABLES

-- Select and verify the database
USE loyalty_db;

SELECT DATABASE();

-- Create the points ledger table
CREATE TABLE points_ledger (
    entry_id CHAR(36) PRIMARY KEY,
    member_id CHAR(36) NOT NULL,
    entry_type VARCHAR(20) NOT NULL,
    points INT NOT NULL,
    source_ref TEXT NOT NULL,
    campaign_id VARCHAR(255) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at DATE NULL,

    CONSTRAINT fk_points_ledger_member
        FOREIGN KEY (member_id)
        REFERENCES member(member_id)
);

-- Verify points ledger structure
DESCRIBE points_ledger;

SHOW CREATE TABLE points_ledger;

-- Verify points ledger foreign key
SELECT
    CONSTRAINT_NAME,
    COLUMN_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME
FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'loyalty_db'
AND TABLE_NAME = 'points_ledger'
AND REFERENCED_TABLE_NAME IS NOT NULL;

-- Create the coupon table
CREATE TABLE coupon (
    code VARCHAR(100) PRIMARY KEY,
    type VARCHAR(30) NOT NULL,
    value DECIMAL(10,2) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NOT NULL,
    max_total_uses INT NOT NULL,
    per_customer_limit INT DEFAULT 1,
    stackable BOOLEAN DEFAULT FALSE,
    campaign_id VARCHAR(255) NULL
);

-- Verify coupon structure
DESCRIBE coupon;


-- MEMBER API: DATABASE VERIFICATION QUERIES

-- View all registered members
SELECT *
FROM member;

-- View selected member details
SELECT member_id, tier, created_at
FROM member;

-- Count registered members
SELECT COUNT(*) AS total_members
FROM member;

-- View latest registrations first
SELECT member_id, tier, created_at
FROM member
ORDER BY created_at DESC;


-- TASK 3: CAMPAIGN AND COUPON REDEMPTION TABLES

-- Select the database
USE loyalty_db;

-- Create the campaign table
CREATE TABLE campaign (
    campaign_id VARCHAR(255) PRIMARY KEY,
    budget_inr DECIMAL(14,2) NOT NULL,
    alert_threshold_pct INT DEFAULT 80,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL
);

-- Create the coupon redemption table
USE loyalty_db;

CREATE TABLE coupon_redemption (
    id CHAR(36) PRIMARY KEY,
    code VARCHAR(100) NOT NULL,
    member_id CHAR(36) NOT NULL,
    txn_id CHAR(36) NOT NULL,
    value_applied DECIMAL(10,2) NOT NULL,
    redeemed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_coupon_redemption_coupon
        FOREIGN KEY (code)
        REFERENCES coupon(code),

    CONSTRAINT fk_coupon_redemption_member
        FOREIGN KEY (member_id)
        REFERENCES member(member_id),

    CONSTRAINT uq_coupon_txn
        UNIQUE (code, txn_id)
);

-- Add the campaign foreign key to coupon
USE loyalty_db;

ALTER TABLE coupon
ADD CONSTRAINT fk_coupon_campaign
FOREIGN KEY (campaign_id)
REFERENCES campaign(campaign_id);

-- Task 5: Create the FIFO redemption allocation table
-- Purpose: Tracks how redeemed points are allocated to original earning entries.

CREATE TABLE points_redemption_allocation (
    allocation_id CHAR(36) PRIMARY KEY,
    redeem_entry_id CHAR(36) NOT NULL,
    earn_entry_id CHAR(36) NOT NULL,
    points_allocated INT NOT NULL,
    points_reversed INT NOT NULL DEFAULT 0,

    CONSTRAINT fk_allocation_redeem
        FOREIGN KEY (redeem_entry_id)
        REFERENCES points_ledger(entry_id),

    CONSTRAINT fk_allocation_earn
        FOREIGN KEY (earn_entry_id)
        REFERENCES points_ledger(entry_id),

    CONSTRAINT uq_redemption_earn
        UNIQUE (redeem_entry_id, earn_entry_id),

    CONSTRAINT chk_points_allocated
        CHECK (points_allocated > 0),

    CONSTRAINT chk_points_reversed
        CHECK (
            points_reversed >= 0
            AND points_reversed <= points_allocated
        )
);


-- TASK 5: POINTS REVERSAL AND RESTORATION
--
-- Additional business rules:
-- 1. When an earning transaction is cancelled, reverse only
--    the remaining unredeemed points from that earning entry.
-- 2. When a redemption transaction is cancelled, restore
--    the redeemed points to their original earning entries.
-- 3. Do not delete or modify the original points ledger entries.
-- 4. Prevent the same earning or redemption transaction
--    from being reversed more than once.
-- 5. Maintain FIFO allocation records when restoring points.
--
-- Earning reversal uses a negative points value.
-- Redemption reversal uses a positive points value.


-- Verify the earning reversal.
-- Original earning: TASK4-TEST-001
-- Reversal: -12 points

SELECT
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref
FROM points_ledger
WHERE source_ref = 'TASK4-TEST-001'
ORDER BY created_at;


-- Verify the redemption reversal.
-- Original redemption: -200 points
-- Restored points: +200

SELECT
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref
FROM points_ledger
WHERE member_id = '057d0363-2927-492c-b25c-89ba936b6182'
AND source_ref = 'REDEMPTION-TEST-001'
ORDER BY created_at;


-- Verify the FIFO allocation restoration.
-- All 200 allocated points should be restored.

SELECT
    points_allocated,
    points_reversed
FROM points_redemption_allocation
WHERE redeem_entry_id = (
    SELECT entry_id
    FROM points_ledger
    WHERE source_ref = 'REDEMPTION-TEST-001'
    AND entry_type = 'redeem'
);


-- ============================================================
-- TASK 6: COUPON VALIDATION AND REDEMPTION
-- ============================================================


-- 1. ADD COUPON VALIDATION COLUMNS
-- Minimum basket amount and Buy X Get Y quantity.

ALTER TABLE coupon
ADD COLUMN min_basket_inr DECIMAL(10,2) NULL;

ALTER TABLE coupon
ADD COLUMN buy_quantity INT NULL;


-- 2. INSERT COUPON TEST DATA

INSERT INTO coupon (
    code,
    type,
    value,
    min_basket_inr,
    buy_quantity,
    valid_from,
    valid_to,
    max_total_uses,
    per_customer_limit,
    stackable,
    campaign_id
)
VALUES
(
    'SAVE20',
    'percent_off',
    20,
    500.00,
    NULL,
    '2026-01-01',
    '2027-12-31',
    100,
    1,
    0,
    NULL
),
(
    'SAVE150',
    'fixed_off',
    150,
    500.00,
    NULL,
    '2026-01-01',
    '2027-12-31',
    100,
    1,
    0,
    NULL
),
(
    'BUY2GET1',
    'buy_x_get_y',
    1,
    300.00,
    2,
    '2026-01-01',
    '2027-12-31',
    100,
    1,
    0,
    NULL
);


-- 3. VERIFY COUPON RECORDS

SELECT *
FROM coupon;

DESCRIBE coupon;


-- 4. TEMPORARY EXPIRY TEST
-- Temporarily expire SAVE20.

UPDATE coupon
SET valid_to = '2026-12-17'
WHERE code = 'SAVE20';

-- Restore the original validity date.

UPDATE coupon
SET valid_to = '2027-12-31'
WHERE code = 'SAVE20';


-- 5. TEMPORARY PER-CUSTOMER USAGE TEST
-- Insert a temporary redemption to test the usage limit.

INSERT INTO coupon_redemption (
    id,
    code,
    member_id,
    txn_id,
    value_applied
)
VALUES (
    UUID(),
    'SAVE20',
    '057d0363-2927-492c-b25c-89ba936b6182',
    UUID(),
    200.00
);

-- Verify the temporary redemption.

SELECT *
FROM coupon_redemption
WHERE code = 'SAVE20'
AND member_id = '057d0363-2927-492c-b25c-89ba936b6182';

-- Remove the temporary test record.

DELETE FROM coupon_redemption
WHERE code = 'SAVE20'
AND member_id = '057d0363-2927-492c-b25c-89ba936b6182';


-- 6. STACKABILITY CONFIGURATION
-- BUY2GET1 was changed to stackable for testing.

UPDATE coupon
SET stackable = 1
WHERE code = 'BUY2GET1';


-- 7. TEMPORARY TOTAL USAGE LIMIT TEST
-- Reduce SAVE150's total usage limit to one.

UPDATE coupon
SET max_total_uses = 1
WHERE code = 'SAVE150';

-- Verify the temporary limit.

SELECT code, max_total_uses, per_customer_limit
FROM coupon
WHERE code = 'SAVE150';

-- Restore the original total usage limit.

UPDATE coupon
SET max_total_uses = 100
WHERE code = 'SAVE150';


-- 8. VERIFY FINAL COUPON CONFIGURATION

SELECT
    code,
    max_total_uses,
    per_customer_limit,
    stackable
FROM coupon
WHERE code IN ('SAVE20', 'SAVE150', 'BUY2GET1');


-- 9. VERIFY COUPON REDEMPTION RECORDS

SELECT *
FROM coupon_redemption
WHERE txn_id = 'TXN-COUPON-001';

SELECT
    code,
    member_id,
    txn_id,
    value_applied
FROM coupon_redemption
WHERE code = 'SAVE20'
AND member_id = '057d0363-2927-492c-b25c-89ba936b6182';

SELECT *
FROM coupon_redemption
WHERE txn_id = 'TXN-SAVE150-001';

SELECT
    code,
    member_id,
    txn_id,
    value_applied
FROM coupon_redemption
WHERE txn_id = 'TXN-STACK-TEST-003';


-- 10. VERIFY STACKING TEST RESULT
-- Only SAVE20 should exist for TXN-STACK-TEST-003.
-- SAVE150 should have been rejected with HTTP 422.

-- Task 7: Create a campaign for liability testing

INSERT INTO campaign (
    campaign_id,
    budget_inr,
    alert_threshold_pct,
    start_date,
    end_date
)
VALUES (
    'TASK7-TEST-CAMPAIGN',
    1000.00,
    80,
    '2026-12-01',
    '2027-12-31'
);

-- Create a test member for the campaign

SET @task7_member_id = UUID();

INSERT INTO member (
    member_id,
    mobile_hash,
    tier
)
VALUES (
    @task7_member_id,
    SHA2(CONCAT('TASK7-TEST-', UUID()), 256),
    'Silver'
);

-- Add 3,200 campaign-linked earning points

INSERT INTO points_ledger (
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref,
    campaign_id,
    expires_at
)
VALUES (
    UUID(),
    @task7_member_id,
    'earn',
    3200,
    'TASK7-TEST-EARN-001',
    'TASK7-TEST-CAMPAIGN',
    '2027-12-01'
);

-- Verify the campaign

SELECT *
FROM campaign
WHERE campaign_id = 'TASK7-TEST-CAMPAIGN';

-- Verify campaign-linked earning entries

SELECT
    entry_id,
    member_id,
    entry_type,
    points,
    campaign_id,
    expires_at
FROM points_ledger
WHERE campaign_id = 'TASK7-TEST-CAMPAIGN';

-- ============================================================
-- SPRINT 2 - SEED DATA VERIFICATION
-- Loyalty Management Application
-- ============================================================

-- 1. VERIFY EARN AND REDEEM TRANSACTIONS
-- Purpose:
-- Checks the number of seeded earn and redeem transactions
-- and calculates the total points for each transaction type.

SELECT
    entry_type,
    COUNT(*) AS total_records,
    SUM(points) AS total_points
FROM points_ledger
WHERE source_ref LIKE 'SEED-M%'
GROUP BY entry_type;


-- 2. VERIFY SEEDED MEMBER BALANCES
-- Purpose:
-- Calculates the current points balance of each seeded member
-- by adding their earn and redeem ledger entries.

SELECT
    m.member_id,
    m.tier,
    SUM(pl.points) AS current_balance
FROM member m
JOIN points_ledger pl
    ON m.member_id = pl.member_id
WHERE pl.source_ref LIKE 'SEED-M%'
GROUP BY m.member_id, m.tier
ORDER BY current_balance;


-- 3. VERIFY FIFO REDEMPTION ALLOCATIONS
-- Purpose:
-- Checks how many FIFO allocation records exist and calculates
-- the total allocated and reversed points.

SELECT
    COUNT(*) AS allocation_records,
    SUM(pra.points_allocated) AS total_allocated,
    SUM(pra.points_reversed) AS total_reversed
FROM points_redemption_allocation pra
JOIN points_ledger redeem
    ON pra.redeem_entry_id = redeem.entry_id
WHERE redeem.source_ref LIKE 'SEED-M%'
  AND redeem.entry_type = 'redeem';


-- 4. CHECK INVALID FIFO ALLOCATIONS
-- Purpose:
-- Checks whether an allocation connects entries belonging
-- to different members or uses an incorrect ledger entry type.
-- Expected result: No records.

SELECT
    pra.allocation_id,
    pra.earn_entry_id,
    pra.redeem_entry_id
FROM points_redemption_allocation pra
JOIN points_ledger earn
    ON pra.earn_entry_id = earn.entry_id
JOIN points_ledger redeem
    ON pra.redeem_entry_id = redeem.entry_id
WHERE earn.member_id != redeem.member_id
   OR earn.entry_type != 'earn'
   OR redeem.entry_type != 'redeem';


-- 5. CHECK FOR OVER-ALLOCATION
-- Purpose:
-- Checks whether the total points allocated from an earn entry
-- exceed the original points earned.
-- Expected result: No records.

SELECT
    earn.entry_id,
    earn.points,
    SUM(pra.points_allocated) AS allocated_points
FROM points_redemption_allocation pra
JOIN points_ledger earn
    ON pra.earn_entry_id = earn.entry_id
GROUP BY earn.entry_id, earn.points
HAVING SUM(pra.points_allocated) > earn.points;


-- 6. VERIFY NON-SEED LEDGER RECORDS
-- Purpose:
-- Checks that existing non-seed ledger records were preserved
-- after refreshing the seed data.

SELECT
    COUNT(*) AS postman_ledger_records,
    COUNT(DISTINCT member_id) AS postman_members
FROM points_ledger
WHERE source_ref NOT LIKE 'SEED-M%';


-- 7. VERIFY NON-SEED FIFO ALLOCATION RECORDS
-- Purpose:
-- Checks that existing non-seed redemption allocation records
-- were preserved after refreshing the seed data.

SELECT
    COUNT(*) AS non_seed_allocation_records
FROM points_redemption_allocation pra
JOIN points_ledger redeem
    ON pra.redeem_entry_id = redeem.entry_id
WHERE redeem.source_ref NOT LIKE 'SEED-M%';


-- 8. VERIFY SEED BACKUP TABLES
-- Purpose:
-- Checks the number of records stored in the backup tables
-- before refreshing the seeded ledger and allocation data.

SELECT COUNT(*) AS backup_ledger_records
FROM points_ledger_seed_backup;

SELECT COUNT(*) AS backup_allocation_records
FROM points_redemption_allocation_seed_backup;


-- ============================================================
-- END OF SEED DATA VERIFICATION
-- ============================================================