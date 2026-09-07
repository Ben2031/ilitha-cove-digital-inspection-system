CREATE DATABASE IF NOT EXISTS ilitha_cove;
USE ilitha_cove;

CREATE TABLE IF NOT EXISTS inspections (
    id INT AUTO_INCREMENT PRIMARY KEY,
    inspection_type ENUM('guest','worker') NOT NULL,
    guest_name VARCHAR(150) NOT NULL,
    adults INT DEFAULT 0,
    children INT DEFAULT 0,
    checkin_date DATE NULL,
    checkout_date DATE NULL,
    inspection_date DATE NOT NULL,
    worker_name VARCHAR(150) NULL,
    start_time TIME NULL,
    end_time TIME NULL,
    overall_condition VARCHAR(50) NULL,
    damage_reported ENUM('Yes','No') DEFAULT 'No',
    missing_items ENUM('Yes','No') DEFAULT 'No',
    maintenance_required ENUM('Yes','No') DEFAULT 'No',
    comments TEXT NULL,
    signature VARCHAR(150) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inspection_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    inspection_id INT NOT NULL,
    area VARCHAR(150) NOT NULL,
    item VARCHAR(200) NOT NULL,
    condition_status VARCHAR(50) NULL,
    present_status VARCHAR(20) NULL,
    cleaned_status VARCHAR(20) NULL,
    issue_description TEXT NULL,
    photo_filename VARCHAR(255) NULL,
    FOREIGN KEY (inspection_id) REFERENCES inspections(id) ON DELETE CASCADE
);
