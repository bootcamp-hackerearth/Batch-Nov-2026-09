# S2-T03 – Member Database Model and Flask Foundation

## 1. Project Details

- Project ID: RET-CP-03
- Project Name: Loyalty Programme & Coupon Redemption
- Sprint: 2
- Pod: 9
- Developer: Bhuvaneshwari V

## 2. Objective

Implement the Flask application foundation, establish MySQL database connectivity and create the Member SQLAlchemy model with appropriate database constraints.

## 3. Technologies Used

- Python
- Flask
- Flask-SQLAlchemy
- MySQL
- PyMySQL
- Flask-Migrate
- Alembic
- Flask-CORS
- python-dotenv
- Pytest

## 4. Implementation

- Flask application factory using create_app().
- Development, testing and production configuration classes.
- Environment-based database configuration.
- Application and database health endpoints.
- Member SQLAlchemy model.
- UUID-based primary key generation.
- SHA-256 hashing of sample mobile and email values.
- Unique mobile hash constraint.
- Default Silver membership tier.
- CHECK constraint for valid membership tiers.
- Automatic creation timestamp.
- Database migration using Flask-Migrate.
- Member insertion and retrieval using SQLAlchemy.
- Duplicate member prevention.

## 5. Database Schema

| Column | Data Type | Constraint |
|---|---|---|
| member_id | CHAR(36) | Primary Key |
| mobile_hash | CHAR(64) | UNIQUE, NOT NULL |
| email_hash | CHAR(64) | Nullable |
| tier | VARCHAR(10) | DEFAULT Silver, CHECK |
| created_at | TIMESTAMP | NOT NULL, CURRENT_TIMESTAMP |

## 6. Automated Testing

Ten Member model test cases were implemented:

1. Successful member creation.
2. Default Silver membership tier.
3. Automatic UUID generation.
4. Duplicate mobile hash prevention.
5. Missing mobile hash rejection.
6. Optional email hash.
7. Invalid membership tier rejection.
8. Automatic timestamp generation.
9. Member retrieval.
10. Dictionary serialization.

A separate testing database is used to protect development data.

## 7. Challenges and Resolutions

### MySQL Authentication

The application initially failed to connect to MySQL because of database configuration issues.

The database URL was corrected to use the appropriate database user and MySQL port 3307. Environment variable loading was also corrected.

### Model Registration

The Member table was initially not detected by Flask-Migrate because the model was not correctly imported through the models package.

The package initialization files were corrected, allowing SQLAlchemy to register the Member model.

### Invalid Membership Tier Test

MySQL correctly rejected the invalid membership tier, but PyMySQL returned an OperationalError instead of the expected IntegrityError.

The test was corrected to verify MySQL error code 3819 and the ck_member_tier constraint.

## 8. Evaluation Matrix Coverage

- Flask application factory.
- Environment configuration.
- CORS configuration.
- SQL DDL and database constraints.
- SQL DML operations.
- Database transactions.
- SQLAlchemy ORM and sessions.
- Flask-Migrate and Alembic.
- Automated database-backed testing.
- Debugging and technical documentation.
- Git version control.

## 9. Conclusion

The Member database foundation has been implemented. It provides the database structure required for subsequent points management, coupon management, membership tiers, expiry processing and campaign liability functionalities.