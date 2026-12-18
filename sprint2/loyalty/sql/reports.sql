SELECT c.campaign_id,
       SUM(c.value * GREATEST(c.max_total_uses - COALESCE(u.used, 0), 0)) AS unredeemed_coupon_inr
FROM coupon c
LEFT JOIN (SELECT code, COUNT(*) AS used
           FROM coupon_redemption
           GROUP BY code) u ON u.code = c.code
WHERE c.type = 'fixed_off' AND c.valid_to >= CURDATE()
GROUP BY c.campaign_id;