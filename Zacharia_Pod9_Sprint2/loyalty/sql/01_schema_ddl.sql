-- =============================================================================
-- RET-CP-03: Loyalty Programme & Coupon Redemption - Schema DDL (MySQL 8.0+)
-- =============================================================================
-- Schema justifications:
-- 1. ENGINE=InnoDB is used on all tables for ACID transactions, foreign keys,
--    and row-level locking (SELECT ... FOR UPDATE in F-02 / T-03).
-- 2. UUIDs use CHAR(36) for fixed-width, index-friendly primary/foreign keys.
-- 3. SHA-256 hex digests and identifiers use bounded VARCHAR instead of TEXT
--    because MySQL cannot enforce UNIQUE/PRIMARY KEY constraints on unbounded
--    TEXT columns without prefix lengths.
-- =============================================================================

USE loyalty_db;

-- Task 1: member (Loyalty member master record - TDD Section 13)
-- Justification:
--   - member_id: Surrogate UUID PK keeps cross-channel identity decoupled from PII.
--   - mobile_hash: Bounded VARCHAR(64) stores SHA-256 hex of normalised mobile
--     with UNIQUE constraint so omnichannel accounts never duplicate per phone.
--   - email_hash: Optional VARCHAR(64) SHA-256 hex (DPDP / privacy compliance).
--   - tier: Constrained via CHECK ('Silver', 'Gold', 'Platinum') matching F-03/R-04.
--   - created_at: Audit timestamp defaulting to server UTC/local timestamp.
CREATE TABLE IF NOT EXISTS member (
    member_id CHAR(36) NOT NULL,
    mobile_hash VARCHAR(64) NOT NULL,
    email_hash VARCHAR(64) NULL,
    tier VARCHAR(16) NOT NULL DEFAULT 'Silver',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_member PRIMARY KEY (member_id),
    CONSTRAINT uq_member_mobile_hash UNIQUE (mobile_hash),
    CONSTRAINT chk_member_tier CHECK (tier IN ('Silver', 'Gold', 'Platinum'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Task 2a: points_ledger (Append-only points movements - TDD Section 13)
-- Justification:
--   - Append-only ledger guarantees balance = SUM(points) across channels (BR-01).
--   - uq_ledger_member_type_ref enforces idempotency per (member_id, entry_type, source_ref)
--     so retries on /loyalty/earn do not double-credit while allowing both earn and redeem
--     to reference the same transaction ID.
--   - chk_ledger_points_sign & chk_ledger_expires_at enforce sign and expiry invariants
--     at the database layer (earn > 0 with expires_at; redeem/expire < 0 without expires_at).
--   - Composite indexes support FIFO redemption ordering (member_id, created_at) and
--     the daily 00:30 IST expiry job (entry_type, expires_at).
CREATE TABLE IF NOT EXISTS points_ledger (
    entry_id CHAR(36) NOT NULL,
    member_id CHAR(36) NOT NULL,
    entry_type VARCHAR(16) NOT NULL,
    points INT NOT NULL,
    source_ref VARCHAR(128) NOT NULL,
    campaign_id VARCHAR(64) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at DATE NULL,
    CONSTRAINT pk_points_ledger PRIMARY KEY (entry_id),
    CONSTRAINT fk_ledger_member FOREIGN KEY (member_id)
        REFERENCES member (member_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT uq_ledger_member_type_ref UNIQUE (member_id, entry_type, source_ref),
    CONSTRAINT chk_ledger_entry_type CHECK (entry_type IN ('earn', 'redeem', 'expire', 'reverse')),
    CONSTRAINT chk_ledger_points_sign CHECK (
        (entry_type = 'earn' AND points > 0)
        OR (entry_type IN ('redeem', 'expire') AND points < 0)
        OR (entry_type = 'reverse' AND points <> 0)
    ),
    CONSTRAINT chk_ledger_expires_at CHECK (
        (entry_type = 'earn' AND expires_at IS NOT NULL)
        OR (entry_type <> 'earn' AND expires_at IS NULL)
    ),
    INDEX idx_ledger_member_created (member_id, created_at),
    INDEX idx_ledger_expiry (entry_type, expires_at),
    INDEX idx_ledger_campaign (campaign_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Task 2b: coupon (Coupon definitions - TDD Section 13)
-- Justification:
--   - code uses VARCHAR(64) PRIMARY KEY for O(1) lookup at < 300 ms p95 validation (F-06).
--   - CHECK constraints enforce F-04 business rules (percent_off 1..50, positive limits,
--     inclusive date range valid_to >= valid_from).
--   - campaign_id is indexed here; fk_coupon_campaign is attached via ALTER TABLE in Task 3
--     once the campaign table is created.
CREATE TABLE IF NOT EXISTS coupon (
    code VARCHAR(64) NOT NULL,
    type VARCHAR(16) NOT NULL,
    value NUMERIC(10, 2) NOT NULL,
    valid_from DATE NOT NULL,
    valid_to DATE NOT NULL,
    max_total_uses INT NOT NULL,
    per_customer_limit INT NOT NULL DEFAULT 1,
    stackable BOOLEAN NOT NULL DEFAULT FALSE,
    campaign_id VARCHAR(64) NOT NULL,
    CONSTRAINT pk_coupon PRIMARY KEY (code),
    CONSTRAINT chk_coupon_type CHECK (type IN ('percent_off', 'fixed_off', 'buy_x_get_y')),
    CONSTRAINT chk_coupon_value CHECK (
        value > 0 AND (type <> 'percent_off' OR (value >= 1 AND value <= 50))
    ),
    CONSTRAINT chk_coupon_dates CHECK (valid_to >= valid_from),
    CONSTRAINT chk_coupon_max_total_uses CHECK (max_total_uses > 0),
    CONSTRAINT chk_coupon_per_customer_limit CHECK (per_customer_limit > 0),
    INDEX idx_coupon_campaign (campaign_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Task 3a: campaign (Promotional budget tracking - TDD Section 13)
-- Justification:
--   - campaign_id uses VARCHAR(64) PK for human-readable campaign identifiers.
--   - NUMERIC(14, 2) avoids binary floating-point rounding on INR budget figures.
--   - alert_threshold_pct defaults to 80 per R-07 and is bounded 1..100.
CREATE TABLE IF NOT EXISTS campaign (
    campaign_id VARCHAR(64) NOT NULL,
    budget_inr NUMERIC(14, 2) NOT NULL,
    alert_threshold_pct INT NOT NULL DEFAULT 80,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    CONSTRAINT pk_campaign PRIMARY KEY (campaign_id),
    CONSTRAINT chk_campaign_budget CHECK (budget_inr > 0),
    CONSTRAINT chk_campaign_alert_pct CHECK (alert_threshold_pct >= 1 AND alert_threshold_pct <= 100),
    CONSTRAINT chk_campaign_dates CHECK (end_date >= start_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Task 3b: Attach foreign key from coupon.campaign_id to campaign.campaign_id via ALTER TABLE
-- Justification:
--   - Enforces referential integrity so coupons cannot belong to non-existent campaigns
--     while preventing accidental deletion of campaigns with active coupons.
ALTER TABLE coupon
    ADD CONSTRAINT fk_coupon_campaign FOREIGN KEY (campaign_id)
        REFERENCES campaign (campaign_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE;

-- Task 3c: coupon_redemption (Coupon usage audit & double-use guard - TDD Section 13)
-- Justification:
--   - uq_redemption_code_txn prevents the same coupon code from being redeemed twice on
--     the same transaction (txn_id), enforcing 409 conflict at DB level.
--   - idx_redemption_code_member enables fast COUNT(*) per member for per_customer_limit
--     checks during < 300 ms p95 validation (F-06).
CREATE TABLE IF NOT EXISTS coupon_redemption (
    id CHAR(36) NOT NULL,
    code VARCHAR(64) NOT NULL,
    member_id CHAR(36) NOT NULL,
    txn_id CHAR(36) NOT NULL,
    value_applied NUMERIC(10, 2) NOT NULL,
    redeemed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pk_coupon_redemption PRIMARY KEY (id),
    CONSTRAINT fk_redemption_coupon FOREIGN KEY (code)
        REFERENCES coupon (code)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT fk_redemption_member FOREIGN KEY (member_id)
        REFERENCES member (member_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT uq_redemption_code_txn UNIQUE (code, txn_id),
    CONSTRAINT chk_redemption_value_applied CHECK (value_applied >= 0),
    INDEX idx_redemption_code_member (code, member_id),
    INDEX idx_redemption_member (member_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
