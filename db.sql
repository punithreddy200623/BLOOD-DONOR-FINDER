CREATE DATABASE blood_donor_finder;
USE blood_donor_finder;

-- Create Donors Table
CREATE TABLE donors (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    phone_number VARCHAR(20),
    blood_type VARCHAR(5),
    age INT,
    state VARCHAR(50),
    district VARCHAR(50),
    health_status VARCHAR(20),
    smoker VARCHAR(10),
    last_donate_date DATE,
    contact_visibility VARCHAR(10)
);
