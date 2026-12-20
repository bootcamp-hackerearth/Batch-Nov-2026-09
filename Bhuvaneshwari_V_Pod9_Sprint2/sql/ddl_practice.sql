USE loyalty_sprint2;

-- Create a temporary table for safe DDL practice.
CREATE TEMPORARY TABLE loyalty_ddl_demo (
    demo_id INT PRIMARY KEY,
    points INT NOT NULL,
    CONSTRAINT ck_demo_points CHECK (points >= 0)
);

-- Add a new column.
ALTER TABLE loyalty_ddl_demo
ADD COLUMN description VARCHAR(100);

-- Insert a valid record.
INSERT INTO loyalty_ddl_demo (
    demo_id,
    points,
    description
)
VALUES (
    1,
    500,
    'Reward points demonstration'
);

-- Display table structure.
DESCRIBE loyalty_ddl_demo;

-- Display records.
SELECT * FROM loyalty_ddl_demo;

-- Remove the temporary table.
DROP TEMPORARY TABLE loyalty_ddl_demo;