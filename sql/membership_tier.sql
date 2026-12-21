WITH tiers AS (
    SELECT 'Silver' AS tier, 1 AS sort_order
    UNION ALL
    SELECT 'Gold' AS tier, 2 AS sort_order
    UNION ALL
    SELECT 'Platinum' AS tier, 3 AS sort_order
),
member_metrics AS (
    SELECT
        m.member_id,
        m.tier,
        COALESCE(
            SUM(CASE WHEN p.entry_type = 'earn' THEN p.points ELSE 0 END),
            0
        ) AS earned_points,
        COALESCE(
            SUM(CASE WHEN p.entry_type = 'redeem' THEN ABS(p.points) ELSE 0 END),
            0
        ) AS redeemed_points,
        COUNT(p.entry_id) AS tx_count
    FROM member m
    LEFT JOIN points_ledger p
        ON m.member_id = p.member_id
    GROUP BY m.member_id, m.tier
)
SELECT
    t.tier,
    COUNT(mm.member_id) AS member_count,
    COALESCE(
        ROUND(
            COUNT(mm.member_id) * 100.0 / NULLIF((SELECT COUNT(*) FROM member), 0),
            2
        ),
        0.0
    ) AS distribution_pct,
    COALESCE(ROUND(AVG(mm.earned_points), 2), 0.0) AS avg_earned_points,
    COALESCE(ROUND(AVG(mm.tx_count), 2), 0.0) AS avg_transactions_per_member,
    COALESCE(SUM(mm.earned_points), 0) AS total_earned_points,
    COALESCE(SUM(mm.redeemed_points), 0) AS total_redeemed_points,
    (
        SELECT COUNT(*)
        FROM (
            SELECT
                m2.member_id,
                m2.tier,
                COALESCE(
                    SUM(CASE WHEN p2.entry_type = 'earn' THEN p2.points ELSE 0 END),
                    0
                ) AS m2_earned
            FROM member m2
            LEFT JOIN points_ledger p2
                ON m2.member_id = p2.member_id
            GROUP BY m2.member_id, m2.tier
        ) per_member
        WHERE per_member.tier = t.tier
          AND per_member.m2_earned > (
              SELECT COALESCE(AVG(all_m.total_earn), 0)
              FROM (
                  SELECT
                      COALESCE(
                          SUM(CASE WHEN p3.entry_type = 'earn' THEN p3.points ELSE 0 END),
                          0
                      ) AS total_earn
                  FROM member m3
                  LEFT JOIN points_ledger p3
                      ON m3.member_id = p3.member_id
                  GROUP BY m3.member_id
              ) all_m
          )
    ) AS members_above_avg_earners
FROM tiers t
LEFT JOIN member_metrics mm
    ON t.tier = mm.tier
GROUP BY t.tier, t.sort_order
HAVING t.tier IN ('Silver', 'Gold', 'Platinum')
ORDER BY t.sort_order;
