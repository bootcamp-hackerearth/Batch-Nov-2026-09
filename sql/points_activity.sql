SELECT
    m.member_id,
    m.tier,

    COALESCE(
        SUM(
            CASE
                WHEN p.entry_type = 'redeem'
                THEN ABS(p.points)
                ELSE 0
            END
        ),
        0
    ) AS total_redeemed_points,

    COUNT(
        CASE
            WHEN p.entry_type = 'redeem'
            THEN p.entry_id
        END
    ) AS redemption_transaction_count,

    COALESCE(
        SUM(
            CASE
                WHEN p.entry_type = 'redeem'
                THEN ABS(p.points) * 0.25
                ELSE 0
            END
        ),
        0
    ) AS redemption_inr_value

FROM member m

LEFT JOIN points_ledger p
    ON m.member_id = p.member_id

GROUP BY
    m.member_id,
    m.tier

ORDER BY
    m.member_id;
