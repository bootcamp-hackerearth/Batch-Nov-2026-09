SELECT m.member_id, m.tier
FROM member m

LEFT JOIN points_ledger p
ON m.member_id = p.member_id

GROUP BY
m.member_id,
m.tier

ORDER BY
m.member_id;
