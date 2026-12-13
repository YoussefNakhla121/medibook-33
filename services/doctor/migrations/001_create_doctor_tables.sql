-- Doctor & Schedule Service (port 5002) - owns doctors and slots.
-- The project uses the official approach (mysql-connector-python + hand-written
-- SQL), so the migration history of this service is kept as ordered SQL files.
-- database/schema.sql is the authoritative full schema for a fresh install;
-- this file is the same statements, kept per service for the ownership record.

CREATE TABLE IF NOT EXISTS doctors (
  doctor_id        INT PRIMARY KEY AUTO_INCREMENT,
  name             VARCHAR(100) NOT NULL,
  specialty        VARCHAR(50) NOT NULL,
  consultation_fee DECIMAL(10,2) NOT NULL,
  room             VARCHAR(20)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS slots (
  slot_id    INT PRIMARY KEY AUTO_INCREMENT,
  doctor_id  INT NOT NULL,
  slot_date  DATE NOT NULL,
  start_time TIME NOT NULL,
  status     ENUM('AVAILABLE','BOOKED') NOT NULL DEFAULT 'AVAILABLE',
  FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id),
  UNIQUE (doctor_id, slot_date, start_time)
) ENGINE=InnoDB;
