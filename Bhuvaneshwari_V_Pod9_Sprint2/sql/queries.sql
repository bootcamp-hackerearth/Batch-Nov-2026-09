USE loyalty_sprint2;

-- 1. Display all members.
SELECT * FROM member;


-- 2. Display all earning transactions.
SELECT *
FROM points_ledger
WHERE entry_type = 'earn';


-- 3. Display all redemption transactions.
SELECT *
FROM points_ledger
WHERE entry_type = 'redeem';


-- 4. Display expired earning lots.
SELECT *
FROM points_ledger
WHERE entry_type = 'earn'
AND expires_at < CURDATE();


-- 5. Display recorded expiry transactions.
SELECT *
FROM points_ledger
WHERE entry_type = 'expire';


-- 6. Display Gold and Platinum members.
SELECT member_id, tier
FROM member
WHERE tier IN ('Gold', 'Platinum');


-- 7. Display currently date-valid coupons.
SELECT code, type, value
FROM coupon
WHERE CURDATE() BETWEEN valid_from AND valid_to;


-- 8. Display percentage coupons.
SELECT code, value
FROM coupon
WHERE type = 'percent_off';


-- 9. Display campaigns with larger budgets.
SELECT campaign_id, budget_inr
FROM campaign
WHERE budget_inr >= 50000
ORDER BY budget_inr DESC;


-- 10. Display the latest ten ledger entries.
SELECT
    member_id,
    entry_type,
    points,
    created_at
FROM points_ledger
ORDER BY created_at DESC, entry_id DESC
LIMIT 10;