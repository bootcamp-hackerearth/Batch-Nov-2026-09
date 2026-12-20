USE loyalty_sprint2;

-- 1. INNER JOIN:
-- Display members with their ledger transactions.

SELECT
    m.member_id,
    m.tier,
    p.entry_type,
    p.points,
    p.created_at
FROM member AS m
INNER JOIN points_ledger AS p
    ON m.member_id = p.member_id;


-- 2. LEFT JOIN:
-- Include members who have no ledger transactions.

SELECT
    m.member_id,
    m.tier,
    COUNT(p.entry_id) AS transaction_count
FROM member AS m
LEFT JOIN points_ledger AS p
    ON m.member_id = p.member_id
GROUP BY m.member_id, m.tier;


-- 3. Find members who never performed a points transaction.

SELECT
    m.member_id,
    m.tier
FROM member AS m
LEFT JOIN points_ledger AS p
    ON m.member_id = p.member_id
WHERE p.entry_id IS NULL;


-- 4. SELF JOIN:
-- Find pairs of members belonging to the same tier.

SELECT
    m1.member_id AS first_member,
    m2.member_id AS second_member,
    m1.tier
FROM member AS m1
INNER JOIN member AS m2
    ON m1.tier = m2.tier
    AND m1.member_id < m2.member_id;


-- 5. Four-table coupon redemption report.

SELECT
    m.member_id,
    m.tier,
    c.code,
    c.type,
    cr.value_applied,
    cr.redeemed_at,
    ca.campaign_id
FROM coupon_redemption AS cr
INNER JOIN member AS m
    ON cr.member_id = m.member_id
INNER JOIN coupon AS c
    ON cr.code = c.code
INNER JOIN campaign AS ca
    ON c.campaign_id = ca.campaign_id;


-- 6. Combined points and coupon report.
-- Aggregate separately to prevent duplicate totals.

SELECT
    m.member_id,
    m.tier,
    COALESCE(p.total_earned, 0) AS total_earned,
    COALESCE(c.total_discount, 0) AS total_coupon_discount
FROM member AS m

LEFT JOIN (
    SELECT
        member_id,
        SUM(points) AS total_earned
    FROM points_ledger
    WHERE entry_type = 'earn'
    GROUP BY member_id
) AS p
    ON m.member_id = p.member_id

LEFT JOIN (
    SELECT
        cr.member_id,
        SUM(cr.value_applied) AS total_discount
    FROM coupon_redemption AS cr
    INNER JOIN coupon AS c
        ON cr.code = c.code
    GROUP BY cr.member_id
) AS c
    ON m.member_id = c.member_id;