-- ---------------------------------------------------------------------------
-- MediBook-33 : Clinic Appointment System
-- Database schema (spec section 4).
--
-- All tables live in one MySQL 8.0 database, clinic_system, so setup stays
-- simple. Each table is still owned by exactly one service (ground rule 1):
--
--   Doctor & Schedule (5002) : doctors, slots
--   Patient           (5004) : patients
--   Appointment       (5001) : appointments
--   Billing           (5003) : insurance_plans, invoices
--   Notification      (5005) : notification_log
--
-- Foreign keys exist only between tables of the same service. Across services
-- the IDs are plain integers checked by calling the owning service's API.
--
-- Run:  mysql -u root -p < database/schema.sql
-- ---------------------------------------------------------------------------

DROP DATABASE IF EXISTS clinic_system;
CREATE DATABASE clinic_system
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE clinic_system;

-- ---------------------------------------------------------------------------
-- Doctor & Schedule Service (port 5002)
-- ---------------------------------------------------------------------------
CREATE TABLE doctors (
  doctor_id        INT PRIMARY KEY AUTO_INCREMENT,
  name             VARCHAR(100) NOT NULL,
  specialty        VARCHAR(50) NOT NULL,
  consultation_fee DECIMAL(10,2) NOT NULL,
  room             VARCHAR(20)
) ENGINE=InnoDB;

CREATE TABLE slots (
  slot_id    INT PRIMARY KEY AUTO_INCREMENT,
  doctor_id  INT NOT NULL,
  slot_date  DATE NOT NULL,
  start_time TIME NOT NULL,
  status     ENUM('AVAILABLE','BOOKED') NOT NULL DEFAULT 'AVAILABLE',
  FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id),
  UNIQUE (doctor_id, slot_date, start_time)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------------
-- Patient Service (port 5004)
-- ---------------------------------------------------------------------------
CREATE TABLE patients (
  patient_id          INT PRIMARY KEY AUTO_INCREMENT,
  name                VARCHAR(100) NOT NULL,
  email               VARCHAR(100) NOT NULL UNIQUE,
  phone               VARCHAR(20) NOT NULL,
  password_hash       VARCHAR(255) NOT NULL,
  insurance_plan_code VARCHAR(20) NULL,               -- NULL = no insurance
  completed_visits    INT NOT NULL DEFAULT 0,
  created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------------
-- Appointment Service (port 5001)
-- ---------------------------------------------------------------------------
CREATE TABLE appointments (
  appointment_id INT PRIMARY KEY AUTO_INCREMENT,
  patient_id     INT NOT NULL,
  doctor_id      INT NOT NULL,
  slot_id        INT NOT NULL,
  reason         VARCHAR(255),
  status         ENUM('CONFIRMED','CANCELLED','COMPLETED') NOT NULL DEFAULT 'CONFIRMED',
  created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------------
-- Billing Service (port 5003)
-- ---------------------------------------------------------------------------
CREATE TABLE insurance_plans (
  plan_code        VARCHAR(20) PRIMARY KEY,
  plan_name        VARCHAR(100) NOT NULL,
  coverage_percent DECIMAL(5,2) NOT NULL,             -- e.g. 80.00 = 80%
  max_coverage     DECIMAL(10,2) NOT NULL             -- EGP cap per visit
) ENGINE=InnoDB;

CREATE TABLE invoices (
  invoice_id         INT PRIMARY KEY AUTO_INCREMENT,
  appointment_id     INT NOT NULL UNIQUE,
  patient_id         INT NOT NULL,
  consultation_fee   DECIMAL(10,2) NOT NULL,
  loyalty_discount   DECIMAL(10,2) NOT NULL,
  insurance_covered  DECIMAL(10,2) NOT NULL,
  booking_fee        DECIMAL(10,2) NOT NULL,
  total              DECIMAL(10,2) NOT NULL,
  status             ENUM('ISSUED','CANCELLED') NOT NULL DEFAULT 'ISSUED',
  created_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------------
-- Notification Service (port 5005)
-- ---------------------------------------------------------------------------
CREATE TABLE notification_log (
  notification_id INT PRIMARY KEY AUTO_INCREMENT,
  appointment_id  INT NOT NULL,
  patient_id      INT NOT NULL,
  channel         ENUM('EMAIL','SMS') NOT NULL,
  type            VARCHAR(30) NOT NULL,               -- CONFIRMED, CANCELLED, COMPLETED, RESCHEDULED
  message         TEXT NOT NULL,
  sent_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------------
-- Limited database user for the five services (spec section 4).
-- Run this part once as an administrator and replace the password.
-- CREATE, ALTER, INDEX and REFERENCES are only needed if the team uses the
-- optional Lab 08 migration approach; this project uses the official
-- hand-written SQL approach, so SELECT/INSERT/UPDATE is enough.
-- ---------------------------------------------------------------------------
CREATE USER IF NOT EXISTS 'clinic_user'@'localhost' IDENTIFIED BY 'clinic_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;
