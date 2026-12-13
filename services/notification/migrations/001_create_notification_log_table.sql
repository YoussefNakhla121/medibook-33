-- Notification Service (port 5005) - owns notification_log.
CREATE TABLE IF NOT EXISTS notification_log (
  notification_id INT PRIMARY KEY AUTO_INCREMENT,
  appointment_id  INT NOT NULL,
  patient_id      INT NOT NULL,
  channel         ENUM('EMAIL','SMS') NOT NULL,
  type            VARCHAR(30) NOT NULL,
  message         TEXT NOT NULL,
  sent_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
