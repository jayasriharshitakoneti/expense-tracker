-- Create the database if it doesn't exist
CREATE DATABASE IF NOT EXISTS expense_tracker CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Switch to the database
USE expense_tracker;

-- Create a user if needed (optional)
-- CREATE USER IF NOT EXISTS 'expense_user'@'%' IDENTIFIED BY 'expense_pass';
-- GRANT ALL PRIVILEGES ON expense_tracker.* TO 'expense_user'@'%';
-- FLUSH PRIVILEGES;