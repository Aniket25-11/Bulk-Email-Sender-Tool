CREATE DATABASE IF NOT EXISTS bulk_email_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bulk_email_db;

CREATE TABLE IF NOT EXISTS campaigns (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  subject VARCHAR(512),
  email_content TEXT NOT NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  status VARCHAR(50) DEFAULT 'draft'
);

CREATE TABLE IF NOT EXISTS recipients (
  id INT AUTO_INCREMENT PRIMARY KEY,
  campaign_id INT NOT NULL,
  email VARCHAR(320) NOT NULL,
  name VARCHAR(255),
  tracking_id CHAR(36) NOT NULL UNIQUE,
  status VARCHAR(50) DEFAULT 'pending',
  sent_at DATETIME NULL,
  followups_sent INT DEFAULT 0,
  FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS responses (
  id INT AUTO_INCREMENT PRIMARY KEY,
  recipient_id INT NOT NULL UNIQUE,
  response_data TEXT,
  responded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  rating INT NULL,
  FOREIGN KEY (recipient_id) REFERENCES recipients(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS email_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  recipient_id INT NOT NULL,
  email_type VARCHAR(50) NOT NULL,
  sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  status VARCHAR(50),
  ses_message_id VARCHAR(255),
  FOREIGN KEY (recipient_id) REFERENCES recipients(id) ON DELETE CASCADE
);
