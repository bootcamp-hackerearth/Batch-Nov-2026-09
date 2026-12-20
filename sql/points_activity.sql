SELECT
    m.member_id,
    m.tier,
    COALESCE(SUM(CASE WHEN p.entry_type = 'earn' THEN p.points ELSE 0 END), 0) AS total_earned,
    COUNT(CASE WHEN p.entry_type = 'earn' THEN 1 END) AS earning_transactions
FROM member m
LEFT JOIN points_ledger p
    ON m.member_id = p.member_id
GROUP BY
    m.member_id,
    m.tier
ORDER BY
    m.member_id;