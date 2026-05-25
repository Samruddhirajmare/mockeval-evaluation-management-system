CREATE DATABASE IF NOT EXISTS mock_eval_db;
USE mock_eval_db;

-- Users table (Admins and Evaluators)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('Admin', 'Evaluator') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Batches table
CREATE TABLE IF NOT EXISTS batches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    start_date DATE,
    end_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Technologies table
CREATE TABLE IF NOT EXISTS technologies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Participants table (Data managed by Admin)
CREATE TABLE IF NOT EXISTS participants (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    batch_id INT,
    technology_id INT,
    FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE SET NULL,
    FOREIGN KEY (technology_id) REFERENCES technologies(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Rounds configuration per Batch and Technology
CREATE TABLE IF NOT EXISTS eval_rounds (
    id INT AUTO_INCREMENT PRIMARY KEY,
    batch_id INT,
    technology_id INT,
    num_rounds INT NOT NULL DEFAULT 1,
    FOREIGN KEY (batch_id) REFERENCES batches(id) ON DELETE CASCADE,
    FOREIGN KEY (technology_id) REFERENCES technologies(id) ON DELETE CASCADE,
    UNIQUE KEY (batch_id, technology_id)
);

-- Evaluation Assignments
CREATE TABLE IF NOT EXISTS assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    evaluator_id INT,
    participant_id INT,
    round_number INT NOT NULL,
    technology_id INT,
    status ENUM('Pending', 'Completed') DEFAULT 'Pending',
    FOREIGN KEY (evaluator_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (participant_id) REFERENCES participants(id) ON DELETE CASCADE,
    FOREIGN KEY (technology_id) REFERENCES technologies(id) ON DELETE CASCADE
);

-- Evaluation Submissions
CREATE TABLE IF NOT EXISTS evaluations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    assignment_id INT UNIQUE,
    score DECIMAL(5,2) NOT NULL,
    comments TEXT,
    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
);

-- Insert default admin (password: admin123)
-- Note: In a real app, use a proper Hashing script. 
-- For this setup, we'll use a placeholder and hash it in the backend logic if needed, 
-- or just insert a pre-hashed string.
-- Using Argon2 or Bcrypt hash for 'admin123'
INSERT INTO users (name, email, password_hash, role) 
VALUES ('System Admin', 'admin@example.com', '$2b$12$K79Bks9GisD/z3S7pQWqGu1eP1Zf7r5z5z5z5z5z5z5z5z5z5z5z5', 'Admin');
