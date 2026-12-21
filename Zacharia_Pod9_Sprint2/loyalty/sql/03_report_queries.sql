-- =============================================================================
-- RET-CP-03: Practical SQL - Optimised Report Queries
-- Evaluation Matrix Row 4:
--   COUNT/SUM/AVG, GROUP BY, HAVING, INNER/LEFT/self joins,
--   correlated subqueries, WITH (CTEs), index-aware & edge-case safe.
-- =============================================================================

USE loyalty_db;

-- -----------------------------------------------------------------------------
-- Query 1: INNER JOIN + GROUP BY + HAVING + COUNT/SUM/AVG
-- Purpose: Active loyalty earners summary (members with >= 1 earn transaction
--          and total earned >= 100 points).
-- Execution choice: INNER JOIN excludes inactive members immediately and uses
--                   idx_ledger_member_created (member_id, created_at) for grouping.
-- -----------------------------------------------------------------------------
SELECT
    m.member_id,
    m.tier,
    COUNT(pl.entry_id) AS earn_txn_count,
    SUM(pl.points) AS total_points_earned,
    ROUND(AVG(pl.points), 2) AS avg_points_per_txn
FROM member AS m
INNER JOIN points_ledger AS pl
    ON pl.member_id = m.member_id
WHERE pl.entry_type = 'earn'
GROUP BY m.member_id, m.tier
HAVING SUM(pl.points) >= 100
ORDER BY total_points_earned DESC;

-- -----------------------------------------------------------------------------
-- Query 2: LEFT JOIN across member, points_ledger, coupon_redemption, coupon
-- Purpose: Omnichannel member value report (points balance + coupons redeemed).
-- Edge cases handled:
--   - Uses pre-aggregated derived tables before LEFT JOIN so many-to-many rows
--     between points_ledger and coupon_redemption do NOT multiply counts/sums.
--   - Uses COALESCE(..., 0) so members with zero transactions/coupons still show 0.
--   - Uses NULLIF(..., 0) to guard against division by zero.
-- -----------------------------------------------------------------------------
SELECT
    m.member_id,
    m.tier,
    COALESCE(lp.net_balance, 0) AS current_points_balance,
    COALESCE(cr.coupons_used, 0) AS coupons_redeemed_count,
    COALESCE(cr.total_coupon_discount_inr, 0.00) AS total_coupon_savings_inr,
    ROUND(
        COALESCE(cr.total_coupon_discount_inr, 0.00) / NULLIF(cr.coupons_used, 0),
        2
    ) AS avg_discount_per_coupon_inr
FROM member AS m
LEFT JOIN (
    SELECT
        member_id,
        SUM(points) AS net_balance
    FROM points_ledger
    GROUP BY member_id
) AS lp
    ON lp.member_id = m.member_id
LEFT JOIN (
    SELECT
        r.member_id,
        COUNT(r.id) AS coupons_used,
        SUM(r.value_applied) AS total_coupon_discount_inr
    FROM coupon_redemption AS r
    INNER JOIN coupon AS c
        ON c.code = r.code
    GROUP BY r.member_id
) AS cr
    ON cr.member_id = m.member_id
ORDER BY current_points_balance DESC, coupons_redeemed_count DESC;

-- -----------------------------------------------------------------------------
-- Query 3: Self-Join on points_ledger
-- Purpose: Identify members who both earned and redeemed points, pairing earn
--          events with subsequent redeem events on the same member_id.
-- Execution choice: idx_ledger_member_created accelerates the equi-join on
--                   member_id and temporal comparison r.created_at >= e.created_at.
-- -----------------------------------------------------------------------------
SELECT
    e.member_id,
    e.entry_id AS earn_entry_id,
    e.points AS points_earned,
    e.created_at AS earned_at,
    r.entry_id AS redeem_entry_id,
    ABS(r.points) AS points_redeemed,
    r.created_at AS redeemed_at
FROM points_ledger AS e
INNER JOIN points_ledger AS r
    ON r.member_id = e.member_id
   AND e.entry_type = 'earn'
   AND r.entry_type = 'redeem'
   AND r.created_at >= e.created_at
ORDER BY e.member_id, e.created_at, r.created_at;

-- -----------------------------------------------------------------------------
-- Query 4: Correlated Subqueries on member
-- Purpose: List each member with their correlated net balance and filter to
--          members whose balance exceeds the average balance of their own tier.
-- Execution choice: Correlated subquery evaluates per-member balance via
--                   idx_ledger_member_created; suitable for targeted tier audits.
-- -----------------------------------------------------------------------------
SELECT
    m.member_id,
    m.tier,
    (
        SELECT COALESCE(SUM(pl.points), 0)
        FROM points_ledger AS pl
        WHERE pl.member_id = m.member_id
    ) AS member_balance
FROM member AS m
WHERE (
    SELECT COALESCE(SUM(pl1.points), 0)
    FROM points_ledger AS pl1
    WHERE pl1.member_id = m.member_id
) > (
    SELECT COALESCE(AVG(tier_totals.bal), 0)
    FROM (
        SELECT
            m2.member_id,
            m2.tier,
            COALESCE(SUM(pl2.points), 0) AS bal
        FROM member AS m2
        LEFT JOIN points_ledger AS pl2
            ON pl2.member_id = m2.member_id
        GROUP BY m2.member_id, m2.tier
    ) AS tier_totals
    WHERE tier_totals.tier = m.tier
)
ORDER BY m.tier, member_balance DESC;

-- -----------------------------------------------------------------------------
-- Query 5: WITH (CTE) - Campaign Promotional Liability & 80% Alert Report (F-08)
-- Purpose: Reconcile campaign budget vs. outstanding points liability (0.25 INR/pt)
--          and unredeemed fixed_off coupon liability, flagging >= alert_threshold_pct.
-- Execution choice: CTEs separate points and coupon aggregations cleanly so MySQL
--                   materializes compact per-campaign summaries before final join.
-- -----------------------------------------------------------------------------
WITH campaign_points AS (
    SELECT
        campaign_id,
        GREATEST(COALESCE(SUM(points), 0), 0) AS net_campaign_points
    FROM points_ledger
    WHERE campaign_id IS NOT NULL
      AND (entry_type <> 'earn' OR expires_at >= CURDATE())
    GROUP BY campaign_id
),
coupon_usage AS (
    SELECT
        c.campaign_id,
        c.code,
        c.type,
        c.value,
        c.max_total_uses,
        c.valid_to,
        COUNT(cr.id) AS redeemed_uses
    FROM coupon AS c
    LEFT JOIN coupon_redemption AS cr
        ON cr.code = c.code
    GROUP BY c.campaign_id, c.code, c.type, c.value, c.max_total_uses, c.valid_to
),
campaign_coupons AS (
    SELECT
        campaign_id,
        COALESCE(
            SUM(
                CASE
                    WHEN valid_to >= CURDATE() AND type = 'fixed_off'
                        THEN GREATEST(max_total_uses - redeemed_uses, 0) * value
                    ELSE 0
                END
            ),
            0.00
        ) AS unredeemed_coupon_inr
    FROM coupon_usage
    GROUP BY campaign_id
)
SELECT
    camp.campaign_id,
    camp.budget_inr,
    ROUND(COALESCE(cp.net_campaign_points, 0) * 0.25, 2) AS points_liability_inr,
    ROUND(COALESCE(cc.unredeemed_coupon_inr, 0.00), 2) AS coupon_liability_inr,
    ROUND(
        (COALESCE(cp.net_campaign_points, 0) * 0.25) + COALESCE(cc.unredeemed_coupon_inr, 0.00),
        2
    ) AS total_liability_inr,
    ROUND(
        (
            ((COALESCE(cp.net_campaign_points, 0) * 0.25) + COALESCE(cc.unredeemed_coupon_inr, 0.00))
            / NULLIF(camp.budget_inr, 0)
        ) * 100,
        2
    ) AS percent_used,
    CASE
        WHEN (
            ((COALESCE(cp.net_campaign_points, 0) * 0.25) + COALESCE(cc.unredeemed_coupon_inr, 0.00))
            / NULLIF(camp.budget_inr, 0)
        ) * 100 >= camp.alert_threshold_pct
            THEN TRUE
        ELSE FALSE
    END AS alert_triggered
FROM campaign AS camp
LEFT JOIN campaign_points AS cp
    ON cp.campaign_id = camp.campaign_id
LEFT JOIN campaign_coupons AS cc
    ON cc.campaign_id = camp.campaign_id
ORDER BY percent_used DESC;
