WITH expiry_entries AS (
    SELECT
        entry_id,
        member_id,
        ABS(points) AS expired_points,
        DATE(created_at) AS expired_date
    FROM points_ledger
    WHERE entry_type = 'expire'
),
member_expiry_stats AS (
    SELECT
        m.member_id,
        m.tier,
        COALESCE(SUM(e.expired_points), 0) AS expired_points,
        COUNT(e.entry_id) AS expiry_transaction_count,
        COALESCE(ROUND(AVG(e.expired_points), 2), 0.0) AS avg_expired_points,
        MIN(e.expired_date) AS first_expired_date,
        MAX(e.expired_date) AS last_expired_date
    FROM member m
    LEFT JOIN expiry_entries e
        ON m.member_id = e.member_id
    GROUP BY
        m.member_id,
        m.tier
),
scheduled_expiry_lots AS (
    SELECT
        member_id,
        COUNT(entry_id) AS scheduled_expiry_lot_count,
        MIN(DATE(expires_at)) AS next_scheduled_expiry_date
    FROM points_ledger
    WHERE entry_type = 'earn'
      AND expires_at IS NOT NULL
      AND DATE(expires_at) >= CURRENT_DATE
    GROUP BY member_id
)
SELECT
    mes.member_id,
    mes.tier,
    mes.expired_points,
    mes.expiry_transaction_count,
    mes.avg_expired_points,
    mes.first_expired_date,
    mes.last_expired_date,
    COALESCE(sel.scheduled_expiry_lot_count, 0) AS scheduled_expiry_lot_count,
    sel.next_scheduled_expiry_date
FROM member_expiry_stats mes
LEFT JOIN scheduled_expiry_lots sel
    ON mes.member_id = sel.member_id
ORDER BY mes.member_id;
