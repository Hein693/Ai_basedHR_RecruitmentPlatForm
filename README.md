# Nexus AI: AI-Powered HR Recruitment & Talent Allocation Platform

A complete, production-grade HR Management, Project Staffing, and Recruitment web application built with **Python**, **MySQL** (with seamless auto-fallback to SQLite), and **Data Mining Algorithms**.

---

## 🌟 Key Features

### 1. Internal Talent Allocation (Data Mining Engine)
- **Vector Space Model (VSM)**: Represents project requirements and internal employees as multidimensional skill vectors with proficiency weights:
  $$\text{Cosine Similarity}(V_{proj}, V_{emp}) = \frac{V_{proj} \cdot V_{emp}}{\|V_{proj}\| \|V_{emp}\|}$$
- **Multi-Criteria Decision Analysis (MCDA / TOPSIS)**: Scores candidate employees across 4 weighted dimensions:
  $$\text{Final Fit} = 0.50 \times \text{SkillMatch} + 0.20 \times \text{Experience} + 0.20 \times \text{Performance} + 0.10 \times \text{Availability}$$
- **Skill Gap Analysis**: Identifies exactly which required skills are matched and highlights missing skills.
- **AI Balanced Team Recommender**: Automatically constructs a balanced project team combining Senior Technical Leadership (>5 yrs) with Mid/Junior execution capacity.
- **1-Click Allocation**: Assign individual engineers or the entire recommended squad directly to client projects.

### 2. External Recruitment & CV Screening (NLP Engine)
- **Multi-Format Resume Parser**: Supports `.pdf`, `.docx`, and `.txt` files with automated entity extraction (email, phone, degree, years of experience).
- **Taxonomy Skill Matcher**: Regex boundary tokenization matched against an active master dictionary of Software, Hardware, AI, IoT, and Soft skills.
- **Institutional Pedigree Score (Local University Dataset)**:
  - Dataset of 10 regional universities benchmarked across 4 engineering tracks:
    - **Software Engineering** (e.g. UIT, UCSY)
    - **Hardware & ECE** (e.g. YTU, MTU)
    - **AI & Data Science** (e.g. UIT, UCSY, MIIT)
    - **IoT & Robotics** (e.g. YTU, MTU, MIIT)
  - Evaluates university program ratings (1.0 to 5.0) and reputation tier bonuses to calculate institutional pedigree.
- **Candidate Leaderboard**: Real-time ranking with interview/offer recruitment pipeline status updates (`Applied`, `Screened`, `Interview`, `Hired`, `Rejected`).

### 3. HR Operations & Dashboard
- **Role-Based Authentication**: Secure HR administrator sign-in.
- **Interactive Analytics**: Chart.js data visualizations for skill distribution, university ratings, and hiring pipelines.
- **Internal Employee Directory**: Manage staff, availability statuses (`Available`, `Partial`, `Busy`), performance ratings, and skill levels.

---

## 🏗️ System Architecture & File Structure

```text
HR/
├── .venv/                      # Python virtual environment
├── .env                        # Environment variables & DB settings
├── .env.example                # Example environment configuration
├── config.py                   # App configuration & thresholds
├── db.py                       # Unified MySQL & SQLite abstraction layer
├── schema.sql                  # Production MySQL 8.0 DDL schema (12 tables)
├── seed_data.py                # Database population script (22 employees, 10 universities, 5 projects, 3 jobs)
├── matcher.py                  # Data mining algorithms: Cosine similarity, MCDA, Team optimization
├── resume_parser.py            # NLP resume parsing, skill matching & university pedigree scoring
├── app.py                      # Flask backend application
├── requirements.txt            # Python dependencies
├── uploads/                    # Resume upload storage
│   ├── sample_ai_engineer_resume.txt
│   ├── sample_embedded_iot_resume.txt
│   └── sample_fullstack_resume.txt
├── templates/                  # Responsive Bootstrap 5 HTML templates
│   ├── base.html               # Main layout with responsive sidebar
│   ├── login.html              # HR authentication page
│   ├── dashboard.html          # Analytics & quick-action dashboard
│   ├── projects.html           # Client projects catalog & project creation modal
│   ├── project_match.html      # AI employee matcher, team recommender & gap analysis
│   ├── recruitment.html        # Job postings & resume screening leaderboard
│   ├── candidate_detail.html   # Detailed candidate evaluation breakdown
│   ├── employees.html          # Internal employee directory
│   └── universities.html       # University engineering ratings & comparisons
└── static/
    ├── css/style.css           # Modern SaaS styling
    └── js/main.js              # Client-side helpers
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+
- MySQL Server (optional — system automatically runs on local SQLite if MySQL is offline!)

### 2. Environment Setup
Activate the virtual environment:
```bash
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# Or on Command Prompt:
.venv\Scripts\activate.bat
```

Install dependencies:
```bash
pip install -r requirements.txt
```

### 3. Database Configuration
By default, `DB_TYPE=auto` in `.env`.
- If you have **MySQL / XAMPP / MariaDB** running on `localhost:3306`:
  1. Create the database: `CREATE DATABASE hr_recruitment_db;`
  2. Configure your MySQL credentials in `.env`:
     ```env
     DB_TYPE=mysql
     MYSQL_HOST=127.0.0.1
     MYSQL_USER=root
     MYSQL_PASSWORD=your_password
     MYSQL_DB=hr_recruitment_db
     MYSQL_PORT=3306
     ```
- If MySQL is not running, the application **automatically uses SQLite (`hr_recruitment.db`)** with zero manual configuration needed!

### 4. Seed the Database
Populate realistic demo records (22 employees, 10 local universities, 5 client projects, 3 jobs, master skills, and HR admin):
```bash
python seed_data.py
```

### 5. Launch the Server
```bash
python app.py
```
Open your browser and navigate to:
👉 **`http://127.0.0.1:5000`**

---

## 🐳 Running with Docker

You can run the application with Docker using either **Docker Compose** or standalone **Docker**.

### Option A: Docker Compose with MySQL 8.0 (Recommended)
This spins up both the web app (with Gunicorn) and a persistent MySQL 8.0 database container:
```bash
docker compose up --build
```
Access the application at **`http://localhost:5000`**.
To stop the services:
```bash
docker compose down
```

### Option B: Docker Compose with SQLite (Zero-dependency)
Runs a single container using persistent local SQLite storage:
```bash
docker compose -f docker-compose.sqlite.yml up --build
```

### Option C: Standalone Docker Run
Build and run the container directly:
```bash
# Build image
docker build -t nexus-hr .

# Run with persistent volume for uploaded resumes and SQLite DB
docker run -d \
  --name nexus-hr \
  -p 5000:5000 \
  -v nexus_uploads:/app/uploads \
  -v nexus_data:/app/data \
  -e DB_TYPE=sqlite \
  -e SEED_DB=true \
  nexus-hr
```

### Run Automated Tests in Docker
```bash
docker run --rm -e DB_TYPE=sqlite -e SEED_DB=true nexus-hr python test_suite.py
```

---

## 🔑 Default HR Admin Credentials
- **Email**: `admin@nexus.hr`
- **Password**: `admin123`

---

## 🧪 Testing the AI Features
1. **Test Project Matching**:
   - Go to **Projects & Matching** from the sidebar.
   - Click **Match Employees** on any project (e.g. *AI Automated Fraud Detection Gateway*).
   - View the ranked candidates, Cosine similarity scores, and click **Assign Entire Team** to allocate the AI-recommended balanced team.
2. **Test CV Screening**:
   - Go to **CV Screening & AI**.
   - Under *Upload Candidate Resumes*, select one of the provided test resumes from the `uploads/` folder:
     - `uploads/sample_ai_engineer_resume.txt` (Graduated from UIT, specialized in PyTorch & NLP)
     - `uploads/sample_embedded_iot_resume.txt` (Graduated from YTU, specialized in STM32 & MQTT)
     - `uploads/sample_fullstack_resume.txt` (Graduated from UCSY, specialized in React & MySQL)
   - Click **Parse & Screen Candidate with AI** to view the candidate fit score and pedigree breakdown!
