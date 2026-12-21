USE loyalty_db;
-- 1. find info and no. of transactions for all members
SELECT
    m.member_id,
    m.tier,
    COUNT(pl.entry_id) AS total_transactions
FROM member m
LEFT JOIN points_ledger pl
    ON m.member_id = pl.member_id
GROUP BY m.member_id, m.tier;

--2. order coupon based on popularity
SELECT
    c.code,
    c.type,
    c.value,
    COUNT(cr.id) AS total_redemptions,
    COALESCE(SUM(cr.value_applied), 0) AS total_discount_given
FROM coupon c
LEFT JOIN coupon_redemption cr
    ON c.code = cr.code
GROUP BY c.code, c.type, c.value
ORDER BY total_redemptions DESC;

--3.copon redemption count for members
SELECT
    m.member_id,
    m.tier,
    (
        SELECT COUNT(*)
        FROM coupon_redemption cr
        WHERE cr.member_id = m.member_id
    ) AS total_coupon_redemptions
FROM member m
ORDER BY total_coupon_redemptions DESC;

--4. count the no. of members in each tier
SELECT tier, COUNT(*) AS member_count
FROM member
GROUP BY tier 
ORDER BY member_count DESC;

--5. to find earn entries and their corresponding expire entries. 
SELECT
    earn.entry_id AS earn_entry_id,
    earn.member_id,
    earn.points AS points_earned,
    earn.created_at AS earned_date,
    expire.entry_id AS expire_entry_id,
    expire.points AS points_expired,
    expire.created_at AS expiry_date
FROM points_ledger earn
JOIN points_ledger expire
    ON expire.source_ref = earn.entry_id
    AND expire.entry_type = 'expire'
WHERE earn.entry_type = 'earn';

