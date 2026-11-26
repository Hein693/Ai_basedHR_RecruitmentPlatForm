import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
import random
import math
import json
import pandas as pd
import numpy as np

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "kaggle_datasets", "large_datasets")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Set random seed for reproducibility
random.seed(42)
np.random.seed(42)

# =============================================================================
# 1. TAXONOMIES & DOMAIN DATA
# =============================================================================
DOMAINS = [
    "AI & Data Science", "Software Engineering", 
    "Hardware/ECE", "IoT & Robotics", "Cloud & DevOps"
]

SKILLS_BY_DOMAIN = {
    "AI & Data Science": [
        "Python", "PyTorch", "TensorFlow", "Scikit-Learn", "Machine Learning", 
        "Deep Learning", "Natural Language Processing", "Computer Vision", 
        "Large Language Models", "Pandas / NumPy", "Data Mining", "Feature Engineering",
        "RAG Architecture", "SQL / MySQL", "HuggingFace", "OpenCV"
    ],
    "Software Engineering": [
        "Python", "JavaScript", "TypeScript", "React", "Node.js", "Django", 
        "Flask", "FastAPI", "Java", "Spring Boot", "C#", ".NET Core", 
        "SQL / MySQL", "PostgreSQL", "REST APIs", "GraphQL", "Docker", "Git / CI/CD"
    ],
    "Hardware/ECE": [
        "Embedded C/C++", "ARM Architecture", "PCB Design", "FPGA / Verilog", 
        "Microcontrollers (STM32/ESP32)", "Circuit Analysis", "Oscilloscope & Debugging",
        "VHDL", "Digital Signal Processing", "KiCad", "Altium Designer"
    ],
    "IoT & Robotics": [
        "IoT Protocols (MQTT/CoAP)", "Raspberry Pi", "ROS / Robotics", 
        "Sensor Interfacing", "BLE / Zigbee", "Edge Computing", "Microcontrollers (STM32/ESP32)",
        "Embedded C/C++", "Python", "CAN Bus", "LiDAR Interfacing"
    ],
    "Cloud & DevOps": [
        "Docker", "Kubernetes", "AWS / Cloud", "Git / CI/CD", "Linux / Bash", 
        "Terraform", "Prometheus", "CI/CD Pipelines", "Python", "Go", "Microservices"
    ]
}

UNIVERSITIES = [
    ("University of Technology (Yatanarpon Cyber City) - UTYCC", "Tier 1", "Pyin Oo Lwin", 4.85, 4.75, 4.60, 4.50),
    ("University of Information Technology (UIT)", "Tier 1", "Yangon", 5.00, 4.90, 3.80, 4.30),
    ("Yangon Technological University (YTU)", "Tier 1", "Yangon", 4.60, 4.40, 4.90, 4.80),
    ("University of Computer Studies, Yangon (UCSY)", "Tier 1", "Yangon", 4.80, 4.70, 3.50, 4.10),
    ("Myanmar Institute of Information Technology (MIIT)", "Tier 1", "Mandalay", 4.70, 4.60, 4.50, 4.60),
    ("Mandalay Technological University (MTU)", "Tier 1", "Mandalay", 4.30, 4.00, 4.70, 4.70),
    ("University of Computer Studies, Mandalay (UCSM)", "Tier 2", "Mandalay", 4.40, 4.20, 3.60, 3.90),
    ("Technological University of Thanlyin", "Tier 2", "Thanlyin", 3.90, 3.50, 4.20, 4.10),
    ("West Yangon Technological University (WYTU)", "Tier 2", "Yangon", 3.80, 3.40, 4.30, 4.00),
    ("National Cyber University of Technology", "Tier 3", "Online/Regional", 3.50, 3.60, 2.80, 3.00)
]

FIRST_NAMES = [
    "Aung", "Kyaw", "Min", "Thura", "Zayar", "Ko Ko", "Htet", "Wai Yan", "Yan Naing", "Kaung",
    "Su Latt", "Thandar", "Ei Phyu", "May", "Hnin", "Khin", "Aye", "Phyo", "Lin", "Zin Mar",
    "Pyae Sone", "Tun", "Nanda", "Su Myat", "Thet Htar", "Nyein", "Hein", "Myat", "San", "Moe"
]

LAST_NAMES = [
    "Kyaw", "Zaw", "Thu", "Win", "Htun", "Oo", "San", "Lwin", "Aung", "Moe",
    "Htet", "Hein", "Soe", "Myint", "Naing", "Aye", "Phyo", "Lin", "Min", "Phoo"
]

TITLES_BY_DOMAIN = {
    "AI & Data Science": ["AI Engineer", "Machine Learning Specialist", "Data Scientist", "Computer Vision Engineer", "NLP Researcher", "Deep Learning Architect"],
    "Software Engineering": ["Full Stack Developer", "Backend Engineer", "Frontend Developer", "Software Architect", "Python Engineer", "Java Enterprise Dev"],
    "Hardware/ECE": ["Embedded Firmware Engineer", "Hardware QA Engineer", "FPGA Design Engineer", "Circuit Designer", "Electronics Engineer"],
    "IoT & Robotics": ["IoT Solutions Architect", "Robotics System Engineer", "Embedded IoT Developer", "Sensor Integration Engineer"],
    "Cloud & DevOps": ["Cloud Infrastructure Architect", "DevOps Engineer", "Site Reliability Engineer", "Kubernetes Admin"]
}

PROJECT_TITLES = [
    ("Autonomous Drone Telemetry Node", "IoT & Robotics", 55000),
    ("Real-Time Banking Fraud Gateway", "AI & Data Science", 65000),
    ("Smart Grid Energy Metering System", "Hardware/ECE", 48000),
    ("Enterprise E-Commerce Scaling", "Software Engineering", 52000),
    ("Medical Radiography Anomaly Detector", "AI & Data Science", 75000),
    ("Warehouse AGV Robotics Fleet Hub", "IoT & Robotics", 85000),
    ("Industrial Vibration Predictive Monitor", "Hardware/ECE", 42000),
    ("Cloud Native Zero-Downtime Microservices", "Cloud & DevOps", 58000),
    ("Patient Health Record NLP Pipeline", "AI & Data Science", 62000),
    ("Smart City Environmental Sensor Grid", "IoT & Robotics", 70000),
    ("High-Frequency Trading API Platform", "Software Engineering", 90000),
    ("Automotive Telematics Gateway ECU", "Hardware/ECE", 64000)
]

# =============================================================================
# 2. GENERATE 500+ LARGE EMPLOYEES POOL
# =============================================================================
def generate_employees(n=500):
    print(f"Generating {n} synthetic employees...")
    records = []
    for i in range(1, n + 1):
        domain = random.choice(DOMAINS)
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        emp_code = f"EMP{i:04d}"
        email = f"{name.lower().replace(' ', '.')}{i}@nexus.com"
        job_title = random.choice(TITLES_BY_DOMAIN[domain])
        
        # Realistic experience distribution: skewed towards 2 to 6 years
        exp = round(float(np.clip(np.random.gamma(shape=3.0, scale=1.5), 0.5, 16.0)), 1)
        
        # Availability distribution: 60% Available, 25% Partial, 15% Busy
        avail = np.random.choice(["Available", "Partial", "Busy"], p=[0.60, 0.25, 0.15])
        
        # Performance rating: normal distribution centered around 4.25
        perf = round(float(np.clip(np.random.normal(loc=4.25, scale=0.45), 2.50, 5.00)), 2)
        
        # Assign 4 to 8 skills tailored to domain + 1 or 2 cross-domain
        domain_skills = random.sample(SKILLS_BY_DOMAIN[domain], k=min(len(SKILLS_BY_DOMAIN[domain]), random.randint(4, 7)))
        other_domain = random.choice([d for d in DOMAINS if d != domain])
        cross_skills = random.sample(SKILLS_BY_DOMAIN[other_domain], k=random.randint(1, 2))
        all_emp_skills = domain_skills + cross_skills
        
        records.append({
            "employee_id": i,
            "emp_code": emp_code,
            "name": name,
            "email": email,
            "department": domain,
            "job_title": job_title,
            "years_experience": exp,
            "performance_score": perf,
            "availability_status": avail,
            "skills": all_emp_skills
        })
    return records

# =============================================================================
# 3. GENERATE 5,000+ PROJECT-EMPLOYEE MATCHING DATASET (ML CLASSIFICATION/REGRESSION)
# =============================================================================
def generate_matching_pairs(employees, n_pairs=5000):
    print(f"Generating {n_pairs} project-employee training pairs with data mining features...")
    rows = []
    
    # 50 simulated projects
    projects = []
    for p_id in range(1, 51):
        template = random.choice(PROJECT_TITLES)
        domain = template[1]
        req_skills = random.sample(SKILLS_BY_DOMAIN[domain], k=random.randint(3, 5))
        # optional cross domain skill
        if random.random() > 0.5:
            req_skills.append("SQL / MySQL" if "SQL / MySQL" not in req_skills else "Docker")
            
        projects.append({
            "project_id": p_id,
            "project_title": f"{template[0]} Phase {p_id}",
            "project_domain": domain,
            "budget": template[2] + random.randint(-5000, 15000),
            "required_seniority_years": random.choice([2.0, 3.0, 4.0, 5.0, 6.0]),
            "required_skills": req_skills
        })

    for _ in range(n_pairs):
        proj = random.choice(projects)
        emp = random.choice(employees)
        
        # Calculate skill overlaps
        proj_skills_set = set([s.lower() for s in proj["required_skills"]])
        emp_skills_set = set([s.lower() for s in emp["skills"]])
        matched_skills = proj_skills_set.intersection(emp_skills_set)
        
        matched_count = len(matched_skills)
        total_req_count = len(proj_skills_set)
        coverage_ratio = round(matched_count / max(1, total_req_count), 4)
        
        # Cosine similarity in skill space with noise
        base_cosine = (matched_count / math.sqrt(total_req_count * len(emp_skills_set))) if emp_skills_set else 0.0
        cosine_sim = round(float(np.clip(base_cosine + np.random.normal(0, 0.02), 0.0, 1.0)), 4)
        
        # Experience difference
        exp_diff = round(emp["years_experience"] - proj["required_seniority_years"], 1)
        exp_score = min(1.0, emp["years_experience"] / 8.0)
        perf_score = (emp["performance_score"] - 1.0) / 4.0
        avail_score = 1.0 if emp["availability_status"] == "Available" else (0.6 if emp["availability_status"] == "Partial" else 0.1)
        
        # Multi-Criteria Composite Score (0 - 100)
        composite_fit = round(
            (0.50 * cosine_sim + 0.20 * exp_score + 0.20 * perf_score + 0.10 * avail_score) * 100.0, 2
        )
        
        # Ground Truth Label
        # Suitable if fit >= 68.0 and not Busy and has at least 2 matching skills
        is_suitable = 1 if (composite_fit >= 68.0 and emp["availability_status"] != "Busy" and matched_count >= 2) else 0
        
        if composite_fit >= 80.0 and is_suitable:
            tier = "High Suitability"
        elif composite_fit >= 68.0 and is_suitable:
            tier = "Moderate Suitability"
        elif emp["availability_status"] == "Busy":
            tier = "Unavailable"
        else:
            tier = "Insufficient Skills"

        rows.append({
            "project_id": proj["project_id"],
            "project_domain": proj["project_domain"],
            "project_budget": proj["budget"],
            "project_required_seniority": proj["required_seniority_years"],
            "employee_id": emp["employee_id"],
            "employee_department": emp["department"],
            "employee_years_exp": emp["years_experience"],
            "employee_performance": emp["performance_score"],
            "employee_availability": emp["availability_status"],
            "experience_diff_years": exp_diff,
            "matched_skills_count": matched_count,
            "required_skills_count": total_req_count,
            "skill_coverage_ratio": coverage_ratio,
            "cosine_skill_similarity": cosine_sim,
            "composite_fit_score": composite_fit,
            "is_suitable_label": is_suitable,
            "suitability_tier": tier
        })

    return pd.DataFrame(rows)

# =============================================================================
# 4. GENERATE 1,500+ RESUME SCREENING & NLP CLASSIFICATION DATASET
# =============================================================================
def generate_resumes(n_resumes=1500):
    print(f"Generating {n_resumes} synthetic candidate resumes with realistic NLP text...")
    
    ACTION_VERBS = ["Architected", "Engineered", "Developed", "Deployed", "Implemented", "Designed", "Optimized", "Spearheaded"]
    PROJECT_TEMPLATES = {
        "AI & Data Science": [
            "fine-tuned transformer LLMs and integrated RAG pipelines using PyTorch and FastAPI.",
            "trained convolutional neural networks for automated medical image anomaly segmentation.",
            "developed XGBoost and deep learning predictive maintenance algorithms on time-series telemetry.",
            "built natural language processing entity recognition models achieving 94% F1-score with HuggingFace."
        ],
        "Software Engineering": [
            "built full-stack enterprise web portal using React, TypeScript, and microservice backend.",
            "designed high-throughput RESTful APIs with Python FastAPI and PostgreSQL handling 50k requests/sec.",
            "migrated legacy monolithic Java systems to scalable Docker and Kubernetes cloud services.",
            "implemented secure JWT authentication, caching with Redis, and automated CI/CD deployment."
        ],
        "Hardware/ECE": [
            "designed 4-layer impedance-controlled PCBs in KiCad and conducted high-speed signal integrity audits.",
            "wrote bare-metal C/C++ firmware and RTOS device drivers on STM32 ARM Cortex microcontrollers.",
            "developed FPGA digital logic modules in Verilog for high-frequency sensor signal processing.",
            "validated RF circuit schematics and performed oscilloscope hardware debugging."
        ],
        "IoT & Robotics": [
            "implemented low-latency ROS 2 navigation nodes with LiDAR and ultrasonic sensor fusion.",
            "developed battery-efficient industrial IoT gateways communicating over MQTT and BLE protocols.",
            "configured edge computing nodes on Raspberry Pi running localized object recognition.",
            "engineered wireless smart telemetry network interfacing with Modbus and industrial sensors."
        ],
        "Cloud & DevOps": [
            "automated cloud infrastructure provisioning using Terraform across multi-region AWS environments.",
            "orchestrated Kubernetes clusters with Helm charts and zero-downtime rolling updates.",
            "built CI/CD pipelines with GitHub Actions, Docker container scanning, and security audits.",
            "set up comprehensive observability, Grafana dashboards, and Prometheus metrics monitoring."
        ]
    }

    rows = []
    for i in range(1, n_resumes + 1):
        domain = random.choice(DOMAINS)
        name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
        email = f"{name.lower().replace(' ', '.')}{i}@gmail.com"
        phone = f"+95 9 {random.randint(200, 999)} {random.randint(100000, 999999)}"
        
        # Pick university
        uni = random.choice(UNIVERSITIES)
        uni_name, uni_tier, city = uni[0], uni[1], uni[2]
        
        # Track ratings index: SE: 3, AI: 4, HW: 5, IoT: 6
        track_rating = uni[4] if domain == "AI & Data Science" else (uni[3] if domain == "Software Engineering" else (uni[5] if domain == "Hardware/ECE" else uni[6]))
        
        exp = round(float(np.clip(np.random.gamma(shape=2.5, scale=1.4), 0.5, 12.0)), 1)
        deg = random.choice(["Bachelor of Engineering", "Bachelor of Computer Science (Honors)", "Master of Science", "Diploma in Software"])
        
        skills_sample = random.sample(SKILLS_BY_DOMAIN[domain], k=random.randint(4, 7))
        if random.random() > 0.4:
            skills_sample.append("Git / CI/CD" if "Git / CI/CD" not in skills_sample else "SQL / MySQL")

        # Synthesize realistic unstructured CV paragraphs
        summary = (
            f"{name} is an experienced {domain} professional with {exp} years of hands-on experience in "
            f"{', '.join(skills_sample[:3])}. Proven track record of architecting scalable systems and delivering "
            f"production-ready solutions in agile engineering environments."
        )
        
        proj1 = f"Project Alpha: {random.choice(ACTION_VERBS)} {random.choice(PROJECT_TEMPLATES[domain])}"
        proj2 = f"Project Beta: {random.choice(ACTION_VERBS)} {random.choice(PROJECT_TEMPLATES[domain])}"
        
        resume_text = (
            f"Candidate: {name}\n"
            f"Email: {email} | Phone: {phone} | Location: {city}, Myanmar\n\n"
            f"Education:\n"
            f"{deg} in {domain}\n"
            f"{uni_name} ({uni_tier})\n\n"
            f"Professional Summary:\n"
            f"{summary}\n\n"
            f"Key Technical Skills:\n"
            f"{', '.join(skills_sample)}\n\n"
            f"Professional Experience ({exp} Years):\n"
            f"- {proj1}\n"
            f"- {proj2}\n"
        )
        
        # Scores
        uni_pedigree = round(float((track_rating / 5.0) * 85.0 + (15.0 if uni_tier == "Tier 1" else 8.0)), 2)
        skill_match = round(float(np.clip(len(skills_sample) * 14.5 + np.random.normal(0, 4), 40.0, 98.0)), 2)
        total_fit = round(float(0.55 * skill_match + 0.25 * uni_pedigree + 0.20 * random.uniform(65.0, 95.0)), 2)
        
        if total_fit >= 82.0 and exp >= 2.5:
            decision = "HIRE"
        elif total_fit >= 70.0:
            decision = "INTERVIEW"
        elif total_fit >= 55.0:
            decision = "CONSIDER"
        else:
            decision = "REJECT"

        rows.append({
            "candidate_id": f"CAND_{i:04d}",
            "full_name": name,
            "email": email,
            "phone": phone,
            "university_name": uni_name,
            "university_tier": uni_tier,
            "degree": deg,
            "years_experience": exp,
            "target_discipline": domain,
            "extracted_skills": json.dumps(skills_sample),
            "university_pedigree_score": uni_pedigree,
            "skill_match_score": skill_match,
            "total_fit_score": total_fit,
            "screening_decision": decision,
            "resume_text": resume_text
        })

    return pd.DataFrame(rows)

# =============================================================================
# 5. RUN EXPORT & SAVE
# =============================================================================
def main():
    print("=======================================================================")
    print(" 🚀 GENERATING EXTENSIVE KAGGLE DATASETS FOR NEXUS AI HR SYSTEM")
    print("=======================================================================")
    
    # 1. Employees Pool (500 records)
    emps = generate_employees(n=500)
    df_emps = pd.DataFrame(emps)
    df_emps["skills"] = df_emps["skills"].apply(lambda s: ", ".join(s))
    emps_csv = os.path.join(OUTPUT_DIR, "large_employees_pool.csv")
    df_emps.to_csv(emps_csv, index=False)
    print(f" -> Saved {len(df_emps)} employees to: {emps_csv}")
    
    # 2. Matching Pairs Dataset (5,000 records for Classification / Regression)
    df_match = generate_matching_pairs(emps, n_pairs=5000)
    match_csv = os.path.join(OUTPUT_DIR, "large_project_employee_matching_5k.csv")
    df_match.to_csv(match_csv, index=False)
    print(f" -> Saved {len(df_match)} matching pairs to: {match_csv}")
    
    # 3. Resume Screening NLP Dataset (1,500 records with full text)
    df_resumes = generate_resumes(n_resumes=1500)
    resumes_csv = os.path.join(OUTPUT_DIR, "large_resumes_nlp_screening_1500.csv")
    df_resumes.to_csv(resumes_csv, index=False)
    print(f" -> Saved {len(df_resumes)} detailed resumes to: {resumes_csv}")
    
    print("\n=======================================================================")
    print(f" ✅ ALL LARGE DATASETS CREATED SUCCESSFULLY IN:")
    print(f"    {OUTPUT_DIR}")
    print("=======================================================================")

if __name__ == "__main__":
    main()
