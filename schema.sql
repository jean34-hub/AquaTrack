-- AquaTrack MySQL / XAMPP MariaDB tables
-- First select your existing AquaTrack database in phpMyAdmin, then run this
-- script in its SQL tab. It creates the tables in the selected database and
-- does not create an administrator or seed demo residents. Use
-- `flask --app run.py init-db` and `create-admin` after.

CREATE TABLE IF NOT EXISTS consumers (
  id INT NOT NULL AUTO_INCREMENT,
  consumer_number VARCHAR(30) NOT NULL,
  first_name VARCHAR(80) NOT NULL,
  last_name VARCHAR(80) NOT NULL,
  phone VARCHAR(40) NOT NULL,
  email VARCHAR(120) NULL,
  address VARCHAR(300) NOT NULL,
  meter_number VARCHAR(40) NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'Active',
  registered_at DATE NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY ix_consumers_consumer_number (consumer_number),
  UNIQUE KEY ix_consumers_meter_number (meter_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS users (
  id INT NOT NULL AUTO_INCREMENT,
  username VARCHAR(80) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'consumer',
  active BOOLEAN NOT NULL DEFAULT TRUE,
  consumer_id INT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY ix_users_username (username),
  UNIQUE KEY ix_users_consumer_id (consumer_id),
  CONSTRAINT fk_users_consumer FOREIGN KEY (consumer_id)
    REFERENCES consumers (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS water_rates (
  id INT NOT NULL AUTO_INCREMENT,
  name VARCHAR(100) NOT NULL,
  effective_from DATE NOT NULL,
  basic_charge DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  price_per_cubic_meter DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  minimum_charge DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  late_penalty DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  due_day INT NOT NULL DEFAULT 15,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_by INT NULL,
  PRIMARY KEY (id),
  KEY ix_water_rates_effective_from (effective_from),
  CONSTRAINT fk_water_rates_created_by FOREIGN KEY (created_by)
    REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS meter_readings (
  id INT NOT NULL AUTO_INCREMENT,
  consumer_id INT NOT NULL,
  previous_reading DECIMAL(12,3) NOT NULL,
  current_reading DECIMAL(12,3) NOT NULL,
  consumption DECIMAL(12,3) NOT NULL,
  reading_date DATE NOT NULL,
  billing_period VARCHAR(7) NOT NULL,
  recorded_by INT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_reading_consumer_period (consumer_id, billing_period),
  KEY ix_meter_readings_consumer_id (consumer_id),
  KEY ix_meter_readings_billing_period (billing_period),
  CONSTRAINT fk_meter_readings_consumer FOREIGN KEY (consumer_id)
    REFERENCES consumers (id),
  CONSTRAINT fk_meter_readings_recorded_by FOREIGN KEY (recorded_by)
    REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS bills (
  id INT NOT NULL AUTO_INCREMENT,
  bill_number VARCHAR(32) NOT NULL,
  consumer_id INT NOT NULL,
  reading_id INT NOT NULL,
  rate_id INT NOT NULL,
  billing_period VARCHAR(7) NOT NULL,
  due_date DATE NOT NULL,
  consumption DECIMAL(12,3) NOT NULL,
  basic_charge DECIMAL(10,2) NOT NULL,
  consumption_charge DECIMAL(10,2) NOT NULL,
  additional_fees DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  previous_balance DECIMAL(10,2) NOT NULL DEFAULT 0.00,
  total_amount DECIMAL(10,2) NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'Unpaid',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY ix_bills_bill_number (bill_number),
  UNIQUE KEY ix_bills_reading_id (reading_id),
  UNIQUE KEY uq_bill_consumer_period (consumer_id, billing_period),
  KEY ix_bills_consumer_id (consumer_id),
  KEY ix_bills_billing_period (billing_period),
  KEY ix_bills_status (status),
  CONSTRAINT fk_bills_consumer FOREIGN KEY (consumer_id)
    REFERENCES consumers (id),
  CONSTRAINT fk_bills_reading FOREIGN KEY (reading_id)
    REFERENCES meter_readings (id),
  CONSTRAINT fk_bills_rate FOREIGN KEY (rate_id)
    REFERENCES water_rates (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS payments (
  id INT NOT NULL AUTO_INCREMENT,
  bill_id INT NOT NULL,
  amount DECIMAL(10,2) NOT NULL,
  payment_date DATE NOT NULL,
  method VARCHAR(30) NOT NULL,
  reference VARCHAR(100) NULL,
  received_by INT NOT NULL,
  remarks VARCHAR(300) NULL,
  PRIMARY KEY (id),
  KEY ix_payments_bill_id (bill_id),
  CONSTRAINT fk_payments_bill FOREIGN KEY (bill_id)
    REFERENCES bills (id),
  CONSTRAINT fk_payments_received_by FOREIGN KEY (received_by)
    REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS notifications (
  id INT NOT NULL AUTO_INCREMENT,
  consumer_id INT NULL,
  title VARCHAR(160) NOT NULL,
  message TEXT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  read_at DATETIME NULL,
  PRIMARY KEY (id),
  KEY ix_notifications_consumer_id (consumer_id),
  CONSTRAINT fk_notifications_consumer FOREIGN KEY (consumer_id)
    REFERENCES consumers (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS announcements (
  id INT NOT NULL AUTO_INCREMENT,
  title VARCHAR(160) NOT NULL,
  body TEXT NOT NULL,
  published_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_by INT NOT NULL,
  PRIMARY KEY (id),
  CONSTRAINT fk_announcements_created_by FOREIGN KEY (created_by)
    REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS payment_configuration (
  id INT NOT NULL AUTO_INCREMENT,
  provider VARCHAR(40) NOT NULL DEFAULT 'GCash',
  account_name VARCHAR(120) NOT NULL,
  account_reference VARCHAR(120) NOT NULL,
  instructions VARCHAR(500) NULL,
  qr_filename VARCHAR(120) NULL,
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  updated_by INT NOT NULL,
  PRIMARY KEY (id),
  CONSTRAINT fk_payment_configuration_updated_by FOREIGN KEY (updated_by)
    REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS audit_logs (
  id INT NOT NULL AUTO_INCREMENT,
  user_id INT NOT NULL,
  action VARCHAR(80) NOT NULL,
  entity_type VARCHAR(50) NOT NULL,
  entity_id VARCHAR(50) NULL,
  details TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_audit_logs_created_at (created_at),
  CONSTRAINT fk_audit_logs_user FOREIGN KEY (user_id)
    REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
