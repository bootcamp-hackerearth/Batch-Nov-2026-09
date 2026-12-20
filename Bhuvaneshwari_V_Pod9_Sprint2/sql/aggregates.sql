-- RET-CP-03: Loyalty Programme & Coupon Redemption
-- Sprint 2: SQL Aggregates and Grouping
-- Task: S2-T17
-- Purpose: Generate business summary reports.

USE loyalty_sprint2;


-- 1. Count the total number of registered members.

SELECT COUNT(*) AS total_members
FROM member;


-- 2. Calculate the total points originally earned.
-- COALESCE returns zero when no earning records exist.

SELECT COALESCE(SUM(points), 0) AS total_points_earned
FROM points_ledger
WHERE entry_type = 'earn';


-- 3. Calculate the total points redeemed.
-- ABS converts negative redemption entries into
-- a positive reporting value.

SELECT COALESCE(SUM(ABS(points)), 0) AS total_points_redeemed
FROM points_ledger
WHERE entry_type = 'redeem';


-- 4. Calculate the total recorded expired points.

SELECT COALESCE(SUM(ABS(points)), 0) AS total_points_expired
FROM points_ledger
WHERE entry_type = 'expire';


-- 5. Calculate average, minimum and maximum points
-- earned per earning transaction.

SELECT
    COALESCE(ROUND(AVG(points), 2), 0) AS average_points,
    COALESCE(MIN(points), 0) AS minimum_points,
    COALESCE(MAX(points), 0) AS maximum_points
FROM points_ledger
WHERE entry_type = 'earn';


-- 6. Count members belonging to each membership tier.

SELECT
    tier,
    COUNT(*) AS total_members
FROM member
GROUP BY tier
ORDER BY total_members DESC;


-- 7. Find members who have earned at least
-- 500 points across their earning transactions.

SELECT
    member_id,
    SUM(points) AS total_points_earned
FROM points_ledger
WHERE entry_type = 'earn'
GROUP BY member_id
HAVING SUM(points) >= 500
ORDER BY total_points_earned DESC;


-- 8. Calculate the usage count and total discount
-- applied for each coupon.
-- Include coupons that have never been redeemed.

SELECT
    c.code,
    COUNT(cr.id) AS total_uses,
    COALESCE(SUM(cr.value_applied), 0) AS total_discount_inr
FROM coupon AS c
LEFT JOIN coupon_redemption AS cr
    ON c.code = cr.code
GROUP BY c.code
ORDER BY total_uses DESC;


-- 9. Classify coupons according to date validity.

SELECT
    CASE
        WHEN CURDATE() < valid_from THEN 'Upcoming'
        WHEN CURDATE() > valid_to THEN 'Expired'
        ELSE 'Currently Valid'
    END AS coupon_status,
    COUNT(*) AS total_coupons
FROM coupon
GROUP BY coupon_status;


-- 10. Calculate recorded coupon spending for
-- each campaign and classify its budget status.
-- This report measures actual recorded discounts,
-- not the full projected campaign liability.

SELECT
    ca.campaign_id,
    ca.budget_inr,
    ca.alert_threshold_pct,

    COALESCE(SUM(cr.value_applied), 0)
        AS coupon_spend_inr,

    ROUND(
        COALESCE(SUM(cr.value_applied), 0)
        * 100 / ca.budget_inr,
        2
    ) AS budget_spent_pct,

    CASE
        WHEN COALESCE(SUM(cr.value_applied), 0)
            >= ca.budget_inr
            THEN 'Budget Reached'

        WHEN COALESCE(SUM(cr.value_applied), 0)
            * 100 / ca.budget_inr
            >= ca.alert_threshold_pct
            THEN 'Alert'

        ELSE 'Normal'
    END AS coupon_spending_status

FROM campaign AS ca

LEFT JOIN coupon AS c
    ON ca.campaign_id = c.campaign_id

LEFT JOIN coupon_redemption AS cr
    ON c.code = cr.code

GROUP BY
    ca.campaign_id,
    ca.budget_inr,
    ca.alert_threshold_pct

ORDER BY budget_spent_pct DESC;