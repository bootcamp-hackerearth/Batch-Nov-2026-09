USE loyalty_sprint2;

-- Create a unique demonstration member.
SET @demo_member = UUID();

START TRANSACTION;

INSERT INTO member (
    member_id,
    mobile_hash,
    email_hash,
    tier
)
VALUES (
    @demo_member,
    SHA2(CONCAT('mobile-', @demo_member), 256),
    SHA2(CONCAT('email-', @demo_member), 256),
    'Silver'
);

-- Earn 500 points.
INSERT INTO points_ledger (
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref,
    expires_at
)
VALUES (
    UUID(),
    @demo_member,
    'earn',
    500,
    UUID(),
    DATE_ADD(CURDATE(), INTERVAL 365 DAY)
);

COMMIT;


-- ======================================
-- DEMONSTRATE ROLLBACK
-- ======================================

START TRANSACTION;

-- Lock the member row.
SELECT member_id
FROM member
WHERE member_id = @demo_member
FOR UPDATE;

-- Record temporary redemption.
INSERT INTO points_ledger (
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref
)
VALUES (
    UUID(),
    @demo_member,
    'redeem',
    -200,
    UUID()
);

-- Expected balance: 300.
SELECT SUM(points) AS pending_balance
FROM points_ledger
WHERE member_id = @demo_member;

-- Undo redemption.
ROLLBACK;

-- Expected balance: 500.
SELECT SUM(points) AS restored_balance
FROM points_ledger
WHERE member_id = @demo_member;


-- ======================================
-- DEMONSTRATE SAVEPOINT
-- ======================================

START TRANSACTION;

SELECT member_id
FROM member
WHERE member_id = @demo_member
FOR UPDATE;

-- First redemption.
INSERT INTO points_ledger (
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref
)
VALUES (
    UUID(),
    @demo_member,
    'redeem',
    -200,
    UUID()
);

-- Create a checkpoint.
SAVEPOINT after_first_redemption;

-- Second redemption.
INSERT INTO points_ledger (
    entry_id,
    member_id,
    entry_type,
    points,
    source_ref
)
VALUES (
    UUID(),
    @demo_member,
    'redeem',
    -200,
    UUID()
);

-- Expected balance: 100.
SELECT SUM(points) AS pending_balance
FROM points_ledger
WHERE member_id = @demo_member;

-- Undo only the second redemption.
ROLLBACK TO SAVEPOINT after_first_redemption;

-- Expected balance: 300.
SELECT SUM(points) AS restored_balance
FROM points_ledger
WHERE member_id = @demo_member;

RELEASE SAVEPOINT after_first_redemption;

COMMIT;


-- Verify committed balance.
SELECT SUM(points) AS final_balance
FROM points_ledger
WHERE member_id = @demo_member;


-- ======================================
-- DEMONSTRATE UPDATE
-- ======================================

START TRANSACTION;

UPDATE member
SET tier = 'Gold'
WHERE member_id = @demo_member;

SELECT member_id, tier
FROM member
WHERE member_id = @demo_member;

-- Undo demonstration tier change.
ROLLBACK;


-- ======================================
-- CLEAN UP ONLY THE DEMONSTRATION DATA
-- ======================================

START TRANSACTION;

DELETE FROM points_ledger
WHERE member_id = @demo_member;

DELETE FROM member
WHERE member_id = @demo_member;

COMMIT;