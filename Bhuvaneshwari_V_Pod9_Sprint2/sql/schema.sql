-- MySQL dump 10.13  Distrib 8.4.13, for Win64 (x86_64)
--
-- Host: localhost    Database: loyalty_sprint2
-- ------------------------------------------------------
-- Server version	8.4.13

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `alembic_version`
--

DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `campaign`
--

DROP TABLE IF EXISTS `campaign`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `campaign` (
  `campaign_id` varchar(100) NOT NULL,
  `budget_inr` decimal(14,2) NOT NULL,
  `alert_threshold_pct` int NOT NULL DEFAULT '80',
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  PRIMARY KEY (`campaign_id`),
  KEY `idx_campaign_dates` (`start_date`,`end_date`),
  CONSTRAINT `ck_campaign_budget` CHECK ((`budget_inr` > 0)),
  CONSTRAINT `ck_campaign_dates` CHECK ((`end_date` >= `start_date`)),
  CONSTRAINT `ck_campaign_threshold` CHECK ((`alert_threshold_pct` between 1 and 100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `coupon`
--

DROP TABLE IF EXISTS `coupon`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `coupon` (
  `code` varchar(50) NOT NULL,
  `type` varchar(20) NOT NULL,
  `value` decimal(10,2) NOT NULL,
  `valid_from` date NOT NULL,
  `valid_to` date NOT NULL,
  `max_total_uses` int NOT NULL,
  `per_customer_limit` int NOT NULL DEFAULT '1',
  `stackable` tinyint(1) NOT NULL DEFAULT '0',
  `campaign_id` varchar(100) NOT NULL,
  `min_basket_inr` decimal(12,2) NOT NULL DEFAULT (0.00),
  `buy_qty` int DEFAULT NULL,
  `get_qty` int DEFAULT NULL,
  PRIMARY KEY (`code`),
  KEY `idx_coupon_campaign` (`campaign_id`),
  KEY `idx_coupon_validity` (`valid_from`,`valid_to`),
  CONSTRAINT `coupon_ibfk_1` FOREIGN KEY (`campaign_id`) REFERENCES `campaign` (`campaign_id`) ON DELETE RESTRICT,
  CONSTRAINT `ck_coupon_customer_limit` CHECK ((`per_customer_limit` > 0)),
  CONSTRAINT `ck_coupon_dates` CHECK ((`valid_to` >= `valid_from`)),
  CONSTRAINT `ck_coupon_fixed_value` CHECK (((`type` <> _utf8mb4'fixed_off') or (`value` > 0))),
  CONSTRAINT `ck_coupon_min_basket` CHECK ((`min_basket_inr` >= 0)),
  CONSTRAINT `ck_coupon_percent` CHECK (((`type` <> _utf8mb4'percent_off') or ((`value` >= 1) and (`value` <= 50)))),
  CONSTRAINT `ck_coupon_quantities` CHECK ((((`type` = _utf8mb4'buy_x_get_y') and (`buy_qty` is not null) and (`get_qty` is not null) and (`buy_qty` > 0) and (`get_qty` > 0)) or ((`type` <> _utf8mb4'buy_x_get_y') and (`buy_qty` is null) and (`get_qty` is null)))),
  CONSTRAINT `ck_coupon_total_uses` CHECK ((`max_total_uses` > 0)),
  CONSTRAINT `ck_coupon_type` CHECK ((`type` in (_utf8mb4'percent_off',_utf8mb4'fixed_off',_utf8mb4'buy_x_get_y'))),
  CONSTRAINT `ck_coupon_usage_limits` CHECK ((`per_customer_limit` <= `max_total_uses`)),
  CONSTRAINT `ck_coupon_value` CHECK ((`value` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `coupon_redemption`
--

DROP TABLE IF EXISTS `coupon_redemption`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `coupon_redemption` (
  `id` char(36) NOT NULL,
  `code` varchar(50) NOT NULL,
  `member_id` char(36) NOT NULL,
  `txn_id` char(36) NOT NULL,
  `value_applied` decimal(10,2) NOT NULL,
  `redeemed_at` timestamp NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_coupon_transaction` (`code`,`txn_id`),
  KEY `member_id` (`member_id`),
  KEY `idx_redemption_code_member` (`code`,`member_id`),
  KEY `idx_redemption_date` (`redeemed_at`),
  KEY `idx_redemption_txn` (`txn_id`),
  CONSTRAINT `coupon_redemption_ibfk_1` FOREIGN KEY (`code`) REFERENCES `coupon` (`code`) ON DELETE RESTRICT,
  CONSTRAINT `coupon_redemption_ibfk_2` FOREIGN KEY (`member_id`) REFERENCES `member` (`member_id`) ON DELETE RESTRICT,
  CONSTRAINT `ck_redemption_value` CHECK ((`value_applied` >= 0))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `member`
--

DROP TABLE IF EXISTS `member`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `member` (
  `member_id` char(36) NOT NULL,
  `mobile_hash` char(64) NOT NULL,
  `email_hash` char(64) DEFAULT NULL,
  `tier` varchar(10) NOT NULL DEFAULT 'Silver',
  `created_at` timestamp NOT NULL DEFAULT (now()),
  PRIMARY KEY (`member_id`),
  UNIQUE KEY `mobile_hash` (`mobile_hash`),
  CONSTRAINT `ck_member_tier` CHECK ((`tier` in (_utf8mb4'Silver',_utf8mb4'Gold',_utf8mb4'Platinum')))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `points_ledger`
--

DROP TABLE IF EXISTS `points_ledger`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `points_ledger` (
  `entry_id` char(36) NOT NULL,
  `member_id` char(36) NOT NULL,
  `entry_type` varchar(10) NOT NULL,
  `points` int NOT NULL,
  `source_ref` varchar(100) NOT NULL,
  `campaign_id` varchar(100) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT (now()),
  `expires_at` date DEFAULT NULL,
  PRIMARY KEY (`entry_id`),
  UNIQUE KEY `uq_ledger_transaction` (`member_id`,`entry_type`,`source_ref`),
  KEY `idx_ledger_campaign` (`campaign_id`),
  KEY `idx_ledger_expiry` (`entry_type`,`expires_at`),
  KEY `idx_ledger_member_created` (`member_id`,`created_at`),
  CONSTRAINT `points_ledger_ibfk_1` FOREIGN KEY (`member_id`) REFERENCES `member` (`member_id`) ON DELETE RESTRICT,
  CONSTRAINT `ck_ledger_entry_type` CHECK ((`entry_type` in (_utf8mb4'earn',_utf8mb4'redeem',_utf8mb4'expire',_utf8mb4'reverse'))),
  CONSTRAINT `ck_ledger_expiry` CHECK ((((`entry_type` = _utf8mb4'earn') and (`expires_at` is not null)) or ((`entry_type` <> _utf8mb4'earn') and (`expires_at` is null)))),
  CONSTRAINT `ck_ledger_points_sign` CHECK ((((`entry_type` = _utf8mb4'earn') and (`points` >= 0)) or ((`entry_type` in (_utf8mb4'redeem',_utf8mb4'expire')) and (`points` < 0)) or ((`entry_type` = _utf8mb4'reverse') and (`points` <> 0))))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-18 21:53:26
