CREATE TABLE points_ledger (
    entry_id     CHAR(36)     NOT NULL,
    member_id    CHAR(36)     NOT NULL,
    entry_type   VARCHAR(10)  NOT NULL,
    points       INT          NOT NULL,
    source_ref   VARCHAR(100) NOT NULL,
    campaign_id  VARCHAR(50)  NULL,
    created_at   TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    expires_at   DATE         NULL,
    PRIMARY KEY (entry_id),
    CONSTRAINT fk_ledger_member   FOREIGN KEY (member_id)   REFERENCES member (member_id),
    CONSTRAINT fk_ledger_campaign FOREIGN KEY (campaign_id) REFERENCES campaign (campaign_id),
    CONSTRAINT uq_ledger_member_type_ref UNIQUE (member_id, entry_type, source_ref),
    CONSTRAINT ck_ledger_entry_type CHECK (entry_type IN ('earn','redeem','expire','reverse')),
    CONSTRAINT ck_ledger_points_sign CHECK (
        (entry_type = 'earn'                 AND points > 0) OR
        (entry_type IN ('redeem','expire')   AND points < 0) OR
        (entry_type = 'reverse'              AND points <> 0)),
    CONSTRAINT ck_ledger_expires_at CHECK (
        (entry_type = 'earn' AND expires_at IS NOT NULL) OR
        (entry_type <> 'earn' AND expires_at IS NULL)),
    KEY ix_ledger_member_created (member_id, created_at),
    KEY ix_ledger_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE coupon (
    code                VARCHAR(50)   NOT NULL,
    type                VARCHAR(15)   NOT NULL,
    value               DECIMAL(10,2) NOT NULL,
    valid_from          DATE          NOT NULL,
    valid_to            DATE          NOT NULL,
    max_total_uses      INT           NOT NULL,
    per_customer_limit  INT           NOT NULL DEFAULT 1,
    stackable           BOOLEAN       NOT NULL DEFAULT FALSE,
    campaign_id         VARCHAR(50)   NOT NULL,
    PRIMARY KEY (code),
    CONSTRAINT fk_coupon_campaign FOREIGN KEY (campaign_id) REFERENCES campaign (campaign_id),
    CONSTRAINT ck_coupon_type CHECK (type IN ('percent_off','fixed_off','buy_x_get_y')),
    CONSTRAINT ck_coupon_value CHECK (value > 0),
    CONSTRAINT ck_coupon_percent_range CHECK (type <> 'percent_off' OR value BETWEEN 1 AND 50),
    CONSTRAINT ck_coupon_dates CHECK (valid_to >= valid_from),
    CONSTRAINT ck_coupon_max_uses CHECK (max_total_uses > 0),
    CONSTRAINT ck_coupon_per_customer CHECK (per_customer_limit >= 1),
    KEY ix_coupon_campaign (campaign_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;




CREATE TABLE campaign (
    campaign_id          VARCHAR(50)    NOT NULL,
    budget_inr           DECIMAL(14,2)  NOT NULL,
    alert_threshold_pct  INT            NOT NULL DEFAULT 80,
    start_date           DATE           NOT NULL,
    end_date             DATE           NOT NULL,
    PRIMARY KEY (campaign_id),
    CONSTRAINT ck_campaign_budget    CHECK (budget_inr > 0),
    CONSTRAINT ck_campaign_threshold CHECK (alert_threshold_pct BETWEEN 1 AND 100),
    CONSTRAINT ck_campaign_dates     CHECK (end_date >= start_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE coupon_redemption (
    id             CHAR(36)       NOT NULL,
    code           VARCHAR(50)    NOT NULL,
    member_id      CHAR(36)       NOT NULL,
    txn_id         CHAR(36)       NOT NULL,
    value_applied  DECIMAL(10,2)  NOT NULL,
    redeemed_at    TIMESTAMP(6)   NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (id),
    CONSTRAINT fk_redemption_coupon FOREIGN KEY (code)      REFERENCES coupon (code),
    CONSTRAINT fk_redemption_member FOREIGN KEY (member_id) REFERENCES member (member_id),
    CONSTRAINT uq_redemption_code_txn UNIQUE (code, txn_id),
    CONSTRAINT ck_redemption_value CHECK (value_applied >= 0),
    KEY ix_redemption_code_member (code, member_id),
    KEY ix_redemption_txn (txn_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


CREATE TABLE member (
    member_id    CHAR(36)     NOT NULL,
    mobile_hash  CHAR(64)     NOT NULL,
    email_hash   CHAR(64)     NULL,
    tier         VARCHAR(10)  NOT NULL DEFAULT 'Silver',
    created_at   TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    PRIMARY KEY (member_id),
    CONSTRAINT uq_member_mobile_hash UNIQUE (mobile_hash),
    CONSTRAINT ck_member_tier CHECK (tier IN ('Silver','Gold','Platinum')),
    CONSTRAINT ck_member_mobile_hash_len CHECK (CHAR_LENGTH(mobile_hash) = 64),
    CONSTRAINT ck_member_email_hash_len  CHECK (email_hash IS NULL OR CHAR_LENGTH(email_hash) = 64),
    KEY ix_member_tier (tier)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;