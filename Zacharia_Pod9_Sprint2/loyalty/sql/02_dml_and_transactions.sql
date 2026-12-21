-- =============================================================================
-- RET-CP-03: Practical SQL - DML, DDL (ALTER/DROP), Transactions, SAVEPOINT & ROLLBACK
-- Evaluation Matrix Row 3:
--   CREATE/ALTER/DROP; keys & constraints; INSERT/UPDATE/DELETE with WHERE;
--   COMMIT, ROLLBACK, SAVEPOINT; transaction with ROLLBACK for F-02 write path.
-- =============================================================================

USE loyalty_db;

-- -----------------------------------------------------------------------------
-- 1. DDL Demo (CREATE / ALTER / DROP) on a scratch staging table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS loyalty_staging_audit (
    audit_id INT AUTO_INCREMENT PRIMARY KEY,
    member_id CHAR(36) NOT NULL,
    note VARCHAR(120) NOT NULL
) ENGINE=InnoDB;

ALTER TABLE loyalty_staging_audit
    ADD COLUMN created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;

DROP TABLE IF EXISTS loyalty_staging_audit;

-- -----------------------------------------------------------------------------
-- 2. DML: INSERT, UPDATE with WHERE, DELETE with WHERE (inside rollbackable demo)
-- -----------------------------------------------------------------------------
START TRANSACTION;

INSERT INTO campaign (campaign_id, budget_inr, alert_threshold_pct, start_date, end_date)
VALUES ('SQL-DEMO-CAMP', 100000.00, 80, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 30 DAY))
ON DUPLICATE KEY UPDATE budget_inr = VALUES(budget_inr);

INSERT INTO member (member_id, mobile_hash, email_hash, tier)
VALUES (
    '11111111-1111-4111-8111-111111111111',
    SHA2('+919876500001', 256),
    SHA2('demo1@retail.example', 256),
    'Silver'
)
ON DUPLICATE KEY UPDATE tier = tier;

INSERT INTO coupon (
    code, type, value, valid_from, valid_to,
    max_total_uses, per_customer_limit, stackable, campaign_id
)
VALUES (
    'SQLDEMO10', 'percent_off', 10.00,
    CURDATE(), DATE_ADD(CURDATE(), INTERVAL 15 DAY),
    100, 1, FALSE, 'SQL-DEMO-CAMP'
)
ON DUPLICATE KEY UPDATE max_total_uses = VALUES(max_total_uses);

INSERT INTO points_ledger (
    entry_id, member_id, entry_type, points, source_ref, campaign_id, expires_at
)
VALUES (
    '22222222-2222-4222-8222-222222222222',
    '11111111-1111-4111-8111-111111111111',
    'earn',
    500,
    'SQL-DEMO-TXN-1',
    'SQL-DEMO-CAMP',
    DATE_ADD(CURDATE(), INTERVAL 365 DAY)
)
ON DUPLICATE KEY UPDATE points = points;

-- SAVEPOINT + partial ROLLBACK + UPDATE with WHERE + DELETE with WHERE
SAVEPOINT sp_before_tier_update;

UPDATE member
SET tier = 'Gold'
WHERE member_id = '11111111-1111-4111-8111-111111111111';

-- Roll back the tentative tier change to the savepoint
ROLLBACK TO SAVEPOINT sp_before_tier_update;

-- Valid conditional UPDATE with WHERE
UPDATE coupon
SET max_total_uses = 150
WHERE code = 'SQLDEMO10';

-- Cleanly demonstrate DELETE with WHERE on a transient redemption row
INSERT INTO coupon_redemption (id, code, member_id, txn_id, value_applied)
VALUES (
    '33333333-3333-4333-8333-333333333333',
    'SQLDEMO10',
    '11111111-1111-4111-8111-111111111111',
    '44444444-4444-4444-8444-444444444444',
    100.00
);

DELETE FROM coupon_redemption
WHERE id = '33333333-3333-4333-8333-333333333333';

COMMIT;

-- -----------------------------------------------------------------------------
-- 3. F-02 Write Path Transaction with Row Lock (SELECT ... FOR UPDATE) & ROLLBACK
--    Demonstrates concurrency safety (T-03) and failure rollback when
--    requested redemption exceeds available balance.
-- -----------------------------------------------------------------------------
START TRANSACTION;

-- Step A: Lock member row so concurrent transactions serialize on this account
SELECT member_id, tier
FROM member
WHERE member_id = '11111111-1111-4111-8111-111111111111'
FOR UPDATE;

-- Step B: Compute unexpired available balance
SELECT COALESCE(SUM(points), 0) AS current_balance
FROM points_ledger
WHERE member_id = '11111111-1111-4111-8111-111111111111'
  AND (entry_type <> 'earn' OR expires_at >= CURDATE());

-- Step C: Simulate invalid/overdraw redemption (e.g., 600 > 500 available) -> ROLLBACK
INSERT INTO points_ledger (
    entry_id, member_id, entry_type, points, source_ref, campaign_id, expires_at
)
VALUES (
    UUID(),
    '11111111-1111-4111-8111-111111111111',
    'redeem',
    -600,
    'SQL-DEMO-OVERDRAW',
    NULL,
    NULL
);

-- Abort write path because balance would drop below 0 (R-03) -> restores balance to 500
ROLLBACK;

-- -----------------------------------------------------------------------------
-- 4. Clean up SQL demo fixtures so production/dev data stays clean
-- -----------------------------------------------------------------------------
DELETE FROM points_ledger WHERE member_id = '11111111-1111-4111-8111-111111111111';
DELETE FROM coupon WHERE code = 'SQLDEMO10';
DELETE FROM member WHERE member_id = '11111111-1111-4111-8111-111111111111';
DELETE FROM campaign WHERE campaign_id = 'SQL-DEMO-CAMP';
