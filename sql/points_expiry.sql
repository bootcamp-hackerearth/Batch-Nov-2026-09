-- P5: Points Expiry Report
-- Provisional FIFO allocation: deductions are applied to oldest earning lots.

WITH ledger_summary AS (
    SELECT
        member_id,

        COALESCE(
            SUM(
                CASE
                    WHEN entry_type = 'expire'
                    THEN ABS(points)
                    ELSE 0
                END
            ), 0
        ) AS total_expired_points,

        COALESCE(
            SUM(
                CASE
                    WHEN entry_type IN ('redeem', 'expire')
                    THEN ABS(points)

                    -- Assumption: negative reversal reduces balance;
                    -- positive reversal restores balance.
                    WHEN entry_type = 'reverse' AND points < 0
                    THEN ABS(points)

                    WHEN entry_type = 'reverse' AND points > 0
                    THEN -ABS(points)

                    ELSE 0
                END
            ), 0
        ) AS net_deductions

    FROM points_ledger
    GROUP BY member_id
),

earn_lots AS (
    SELECT
        entry_id,
        member_id,
        points,
        expires_at,
        created_at,

        SUM(points) OVER (
            PARTITION BY member_id
            ORDER BY created_at, entry_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_earned

    FROM points_ledger
    WHERE entry_type = 'earn'
),

remaining_lots AS (
    SELECT
        e.member_id,
        e.entry_id,
        e.expires_at,

        CASE
            WHEN COALESCE(s.net_deductions, 0) >= e.cumulative_earned
            THEN 0

            WHEN COALESCE(s.net_deductions, 0)
                 <= e.cumulative_earned - e.points
            THEN e.points

            ELSE e.cumulative_earned - COALESCE(s.net_deductions, 0)
        END AS remaining_points

    FROM earn_lots e
    LEFT JOIN ledger_summary s
        ON e.member_id = s.member_id
),

expiry_summary AS (
    SELECT
        member_id,

        SUM(
            CASE
                WHEN DATE(expires_at) > :today
                THEN remaining_points
                ELSE 0
            END
        ) AS remaining_points_approaching_expiry,

        SUM(
            CASE
                WHEN DATE(expires_at) >= :today
                 AND DATE(expires_at) <= :cutoff
                THEN remaining_points
                ELSE 0
            END
        ) AS points_expiring_next_30_days,

        MIN(
            CASE
                WHEN DATE(expires_at) > :today
                THEN DATE(expires_at)
                ELSE NULL
            END
        ) AS earliest_upcoming_expiry_date

    FROM remaining_lots
    GROUP BY member_id
)

SELECT
    m.member_id,
    m.tier,

    COALESCE(s.total_expired_points, 0)
        AS total_expired_points,

    COALESCE(e.remaining_points_approaching_expiry, 0)
        AS remaining_points_approaching_expiry,

    COALESCE(e.points_expiring_next_30_days, 0)
        AS points_expiring_next_30_days,

    e.earliest_upcoming_expiry_date

FROM member m

LEFT JOIN ledger_summary s
    ON m.member_id = s.member_id

LEFT JOIN expiry_summary e
    ON m.member_id = e.member_id

ORDER BY m.member_id;