USE loyalty_sprint2;

-- 1. Scalar subquery:
-- Transactions with earned points above average.

SELECT
    member_id,
    points
FROM points_ledger
WHERE entry_type = 'earn'
AND points > (
    SELECT AVG(points)
    FROM points_ledger
    WHERE entry_type = 'earn'
);


-- 2. EXISTS:
-- Members who have redeemed points.

SELECT
    m.member_id,
    m.tier
FROM member AS m
WHERE EXISTS (
    SELECT 1
    FROM points_ledger AS p
    WHERE p.member_id = m.member_id
    AND p.entry_type = 'redeem'
);


-- 3. Correlated subquery:
-- Retrieve the latest ledger entry for each member.

SELECT
    m.member_id,
    m.tier,
    (
        SELECT p.entry_type
        FROM points_ledger AS p
        WHERE p.member_id = m.member_id
        ORDER BY p.created_at DESC, p.entry_id DESC
        LIMIT 1
    ) AS latest_transaction_type
FROM member AS m;


-- 4. Subquery:
-- Identify campaigns containing coupons.

SELECT
    campaign_id,
    budget_inr
FROM campaign
WHERE campaign_id IN (
    SELECT DISTINCT campaign_id
    FROM coupon
);


-- 5. CTE:
-- Calculate total earned points by member.

WITH member_earnings AS (

    SELECT
        member_id,
        SUM(points) AS total_earned
    FROM points_ledger
    WHERE entry_type = 'earn'
    GROUP BY member_id

)

SELECT
    m.member_id,
    m.tier,
    COALESCE(e.total_earned, 0) AS total_earned
FROM member AS m
LEFT JOIN member_earnings AS e
    ON m.member_id = e.member_id;


-- 6. CTE:
-- Calculate campaign coupon redemption spending.

WITH coupon_spending AS (

    SELECT
        c.campaign_id,
        SUM(cr.value_applied) AS total_discount
    FROM coupon AS c
    INNER JOIN coupon_redemption AS cr
        ON c.code = cr.code
    GROUP BY c.campaign_id

)

SELECT
    ca.campaign_id,
    ca.budget_inr,
    COALESCE(cs.total_discount, 0) AS redeemed_coupon_spend
FROM campaign AS ca
LEFT JOIN coupon_spending AS cs
    ON ca.campaign_id = cs.campaign_id;