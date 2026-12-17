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
