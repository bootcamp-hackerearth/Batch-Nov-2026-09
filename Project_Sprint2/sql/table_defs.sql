CREATE TABLE member (
    member_id CHAR(36) PRIMARY KEY,
    mobile_hash CHAR(64) NOT NULL UNIQUE,
    email_hash CHAR(64) NULL,
    tier VARCHAR(10) NOT NULL DEFAULT 'Silver',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_member_tier
        CHECK (tier IN ('Silver', 'Gold', 'Platinum'))
);

CREATE TABLE campaign (
    campaign_id VARCHAR(50) PRIMARY KEY,
    budget_inr DECIMAL(14,2) NOT NULL,
    alert_threshold_pct INT NOT NULL DEFAULT 80,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    CONSTRAINT chk_campaign_dates
        CHECK (start_date <= end_date)
);

CREATE TABLE points_ledger (
    entry_id CHAR(36) PRIMARY KEY,
    member_id CHAR(36) NOT NULL,
    entry_type VARCHAR(10) NOT NULL,
    points INT NOT NULL,
    source_ref VARCHAR(100) NOT NULL,
    campaign_id VARCHAR(50) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATE NULL,

    CONSTRAINT fk_ledger_member
        FOREIGN KEY (member_id)
        REFERENCES member(member_id),

    CONSTRAINT fk_ledger_campaign
        FOREIGN KEY (campaign_id)
        REFERENCES campaign(campaign_id),

    CONSTRAINT chk_ledger_entry_type
        CHECK (entry_type IN ('earn', 'redeem', 'expire', 'reverse')),

    CONSTRAINT chk_ledger_points_sign
        CHECK (
            (entry_type = 'earn' AND points > 0)
            OR
            (entry_type IN ('redeem', 'expire') AND points < 0)
            OR
            (entry_type = 'reverse' AND points != 0)
        ),

    CONSTRAINT chk_ledger_expiry
        CHECK (
            (entry_type = 'earn' AND expires_at IS NOT NULL)
            OR
            (entry_type IN ('redeem', 'expire', 'reverse') AND expires_at IS NULL)
        )
);

CREATE TABLE coupon (
    code VARCHAR(50) PRIMARY KEY,
    type VARCHAR(20) NOT NULL,
    value DECIMAL(10,2) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NOT NULL,
    max_total_uses INT NOT NULL,
    per_customer_limit INT NOT NULL DEFAULT 1,
    stackable BOOLEAN NOT NULL DEFAULT FALSE,
    campaign_id VARCHAR(50) NULL,

    CONSTRAINT fk_coupon_campaign
        FOREIGN KEY (campaign_id)
        REFERENCES campaign(campaign_id),

    CONSTRAINT chk_coupon_type
        CHECK (type IN ('percent_off', 'fixed_off', 'buy_x_get_y')),

    CONSTRAINT chk_coupon_percent
        CHECK (type != 'percent_off' OR (value >= 1 AND value <= 50)),

    CONSTRAINT chk_coupon_dates
        CHECK (valid_from <= valid_to),

    CONSTRAINT chk_coupon_limits
        CHECK (max_total_uses > 0 AND per_customer_limit > 0)
);

CREATE TABLE coupon_redemption (
    id CHAR(36) PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    member_id CHAR(36) NOT NULL,
    txn_id CHAR(36) NOT NULL,
    value_applied DECIMAL(10,2) NOT NULL,
    redeemed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_redemption_coupon
        FOREIGN KEY (code)
        REFERENCES coupon(code),

    CONSTRAINT fk_redemption_member
        FOREIGN KEY (member_id)
        REFERENCES member(member_id),

    CONSTRAINT uq_coupon_txn
        UNIQUE (code, txn_id)
);