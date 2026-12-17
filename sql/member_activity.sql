SELECT
m.member_id,
m.tier,
COUNT(p.entry_id) AS transaction_count
FROM member m
LEFT JOIN points_ledger p
ON m.member_id = p.member_id
GROUP BY
m.member_id,
m.tier
ORDER BY
m.member_id;
