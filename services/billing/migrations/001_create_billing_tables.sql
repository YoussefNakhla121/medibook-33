-- Billing Service (port 5003) - owns insurance_plans and invoices.
CREATE TABLE IF NOT EXISTS insurance_plans (
  plan_code        VARCHAR(20) PRIMARY KEY,
  plan_name        VARCHAR(100) NOT NULL,
  coverage_percent DECIMAL(5,2) NOT NULL,
  max_coverage     DECIMAL(10,2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS invoices (
  invoice_id        INT PRIMARY KEY AUTO_INCREMENT,
  appointment_id    INT NOT NULL UNIQUE,
  patient_id        INT NOT NULL,
  consultation_fee  DECIMAL(10,2) NOT NULL,
  loyalty_discount  DECIMAL(10,2) NOT NULL,
  insurance_covered DECIMAL(10,2) NOT NULL,
  booking_fee       DECIMAL(10,2) NOT NULL,
  total             DECIMAL(10,2) NOT NULL,
  status            ENUM('ISSUED','CANCELLED') NOT NULL DEFAULT 'ISSUED',
  created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
