-- =====================================================================
-- AI-Powered HR Recruitment & Talent Allocation System - MySQL 8.0 Schema
-- =====================================================================

CREATE DATABASE IF NOT EXISTS hr_recruitment_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE hr_recruitment_db;

-- 1. HR Administrators & Users
CREATE TABLE IF NOT EXISTS hr_users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'HR Admin',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_email (email)
) ENGINE=InnoDB;

-- 2. Master Skills Taxonomy
CREATE TABLE IF NOT EXISTS skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    skill_name VARCHAR(100) NOT NULL UNIQUE,
    category ENUM('Software', 'Hardware', 'AI', 'IoT', 'Soft Skills') NOT NULL,
    INDEX idx_skill_category (category)
) ENGINE=InnoDB;

-- 3. Internal Employees
CREATE TABLE IF NOT EXISTS employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    emp_code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    department VARCHAR(100) NOT NULL,
    job_title VARCHAR(100) NOT NULL,
    years_experience DECIMAL(4,1) NOT NULL DEFAULT 0.0,
    current_availability_status ENUM('Available', 'Busy', 'Partial') NOT NULL DEFAULT 'Available',
    performance_score DECIMAL(3,2) NOT NULL DEFAULT 4.00,
    bio TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_emp_dept (department),
    INDEX idx_emp_status (current_availability_status)
) ENGINE=InnoDB;

-- 4. Employee Skills (Many-to-Many)
CREATE TABLE IF NOT EXISTS employee_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency_level ENUM('Beginner', 'Intermediate', 'Expert') NOT NULL DEFAULT 'Intermediate',
    years_practiced DECIMAL(3,1) DEFAULT 1.0,
    UNIQUE KEY uq_emp_skill (employee_id, skill_id),
    CONSTRAINT fk_emp_skills_emp FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
    CONSTRAINT fk_emp_skills_skill FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 5. Clients
CREATE TABLE IF NOT EXISTS clients (
    id INT AUTO_INCREMENT PRIMARY KEY,
    client_name VARCHAR(150) NOT NULL,
    industry VARCHAR(100),
    contact_email VARCHAR(120),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 6. Client Projects
CREATE TABLE IF NOT EXISTS projects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    client_id INT NOT NULL,
    project_title VARCHAR(150) NOT NULL,
    description TEXT,
    domain ENUM('Software', 'AI', 'Embedded/Hardware', 'IoT') NOT NULL DEFAULT 'Software',
    budget DECIMAL(12,2) DEFAULT 0.00,
    deadline DATE,
    status ENUM('Pending', 'Assigned', 'Completed') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_proj_status (status),
    INDEX idx_proj_domain (domain),
    CONSTRAINT fk_proj_client FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 7. Project Required Skills
CREATE TABLE IF NOT EXISTS project_required_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT NOT NULL,
    skill_id INT NOT NULL,
    weight INT NOT NULL DEFAULT 3 COMMENT '1 (Nice to have) to 5 (Critical)',
    min_proficiency ENUM('Beginner', 'Intermediate', 'Expert') NOT NULL DEFAULT 'Intermediate',
    UNIQUE KEY uq_proj_skill (project_id, skill_id),
    CONSTRAINT fk_prs_proj FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    CONSTRAINT fk_prs_skill FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 8. Project Assignments
CREATE TABLE IF NOT EXISTS project_assignments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT NOT NULL,
    employee_id INT NOT NULL,
    match_score DECIMAL(5,2) DEFAULT 0.00,
    assigned_role VARCHAR(100) DEFAULT 'Team Member',
    assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_proj_emp (project_id, employee_id),
    CONSTRAINT fk_pa_proj FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    CONSTRAINT fk_pa_emp FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 9. Local Universities
CREATE TABLE IF NOT EXISTS universities (
    id INT AUTO_INCREMENT PRIMARY KEY,
    university_name VARCHAR(150) NOT NULL UNIQUE,
    city_state VARCHAR(100),
    reputation_tier ENUM('Tier 1', 'Tier 2', 'Tier 3') NOT NULL DEFAULT 'Tier 2',
    accreditation VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_uni_tier (reputation_tier)
) ENGINE=InnoDB;

-- 10. University Programs & Engineering Track Ratings
CREATE TABLE IF NOT EXISTS university_programs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    university_id INT NOT NULL,
    engineering_track ENUM('Software Engineering', 'Hardware/ECE', 'AI & Data Science', 'IoT & Robotics') NOT NULL,
    program_rating DECIMAL(3,2) NOT NULL DEFAULT 3.00 COMMENT '1.0 to 5.0 score based on curriculum and lab output',
    notable_labs_or_curriculum TEXT,
    UNIQUE KEY uq_uni_track (university_id, engineering_track),
    CONSTRAINT fk_up_uni FOREIGN KEY (university_id) REFERENCES universities(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 11. External Job Postings
CREATE TABLE IF NOT EXISTS job_postings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    department VARCHAR(100) NOT NULL,
    required_skills TEXT NOT NULL COMMENT 'Comma-separated skill names or keywords',
    min_experience DECIMAL(4,1) DEFAULT 0.0,
    target_discipline ENUM('Software Engineering', 'Hardware/ECE', 'AI & Data Science', 'IoT & Robotics') NOT NULL DEFAULT 'Software Engineering',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_job_active (is_active)
) ENGINE=InnoDB;

-- 12. External Candidates & Resume Evaluations
CREATE TABLE IF NOT EXISTS candidates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    job_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL,
    phone VARCHAR(50),
    university_id INT NULL,
    degree VARCHAR(150),
    graduation_year INT,
    raw_resume_text MEDIUMTEXT,
    resume_file_path VARCHAR(255),
    extracted_skills TEXT COMMENT 'JSON array of detected skills',
    university_score DECIMAL(5,2) DEFAULT 0.00,
    skill_match_score DECIMAL(5,2) DEFAULT 0.00,
    total_fit_score DECIMAL(5,2) DEFAULT 0.00,
    status ENUM('Applied', 'Screened', 'Interview', 'Rejected', 'Hired') DEFAULT 'Applied',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_cand_job (job_id),
    INDEX idx_cand_status (status),
    INDEX idx_cand_fit (total_fit_score),
    CONSTRAINT fk_cand_job FOREIGN KEY (job_id) REFERENCES job_postings(id) ON DELETE CASCADE,
    CONSTRAINT fk_cand_uni FOREIGN KEY (university_id) REFERENCES universities(id) ON DELETE SET NULL
) ENGINE=InnoDB;
