-- Patient Service (port 5004) - owns patients.
CREATE TABLE IF NOT EXISTS patients (
  patient_id          INT PRIMARY KEY AUTO_INCREMENT,
  name                VARCHAR(100) NOT NULL,
  email               VARCHAR(100) NOT NULL UNIQUE,
  phone               VARCHAR(20) NOT NULL,
  password_hash       VARCHAR(255) NOT NULL,
  insurance_plan_code VARCHAR(20) NULL,
  completed_visits    INT NOT NULL DEFAULT 0,
  created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
