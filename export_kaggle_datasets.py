import os
import sys
sys.stdout.reconfigure(encoding='utf-8')
import csv
import json
import sqlite3
import pandas as pd
from db import get_connection, execute_query
import matcher
import resume_parser

EXPORT_DIR = os.path.join(os.path.dirname(__file__), "kaggle_datasets")
os.makedirs(EXPORT_DIR, exist_ok=True)

def export_all():
    print(f"Exporting datasets to: {EXPORT_DIR}")
    conn, db_type = get_connection()
    
    # 1. Export Raw Relational Tables to CSV
    tables = [
        "employees", "skills", "employee_skills",
        "universities", "university_programs",
        "clients", "projects", "project_required_skills",
        "project_assignments", "job_postings", "candidates"
    ]
    
    for table in tables:
        df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
        out_csv = os.path.join(EXPORT_DIR, f"{table}.csv")
        df.to_csv(out_csv, index=False)
        print(f" -> Exported {table}.csv ({len(df)} rows)")

    # 2. Generate Feature-Engineered ML Dataset 1: Project-Employee Matching
    # Ideal for training Classification / Regression models (e.g., Random Forest, XGBoost, Neural Nets)
    employees = execute_query("SELECT * FROM employees", fetchall=True)
    all_emp_skills = execute_query("""
        SELECT es.employee_id, s.skill_name, es.proficiency_level, es.years_practiced 
        FROM employee_skills es 
        JOIN skills s ON es.skill_id = s.id
    """, fetchall=True)
    es_map = {}
    for es in all_emp_skills:
        es_map.setdefault(es['employee_id'], []).append(es)

    projects = execute_query("SELECT * FROM projects", fetchall=True)
    
    match_training_rows = []
    for proj in projects:
        p_skills = execute_query("""
            SELECT prs.skill_id, s.skill_name, prs.weight, prs.min_proficiency 
            FROM project_required_skills prs 
            JOIN skills s ON prs.skill_id = s.id 
            WHERE prs.project_id = %s
        """, (proj['id'],), fetchall=True)
        
        ranked = matcher.rank_employees_for_project(employees, es_map, proj, p_skills)
        for r in ranked:
            emp = next(e for e in employees if e["id"] == r["employee_id"])
            match_training_rows.append({
                "project_id": proj["id"],
                "project_domain": proj["domain"],
                "project_budget": proj["budget"],
                "employee_id": emp["id"],
                "employee_department": emp["department"],
                "employee_years_exp": emp["years_experience"],
                "employee_performance": emp["performance_score"],
                "employee_availability": emp["current_availability_status"],
                "matched_skills_count": r["skill_count_matched"],
                "required_skills_count": r["skill_count_total"],
                "skill_coverage_ratio": round(r["skill_count_matched"] / max(1, r["skill_count_total"]), 4),
                "cosine_skill_similarity": r["skill_match_percent"] / 100.0,
                "composite_fit_score": r["final_match_score"],
                "is_suitable_label": 1 if r["final_match_score"] >= 70.0 else 0
            })

    df_match = pd.DataFrame(match_training_rows)
    match_csv = os.path.join(EXPORT_DIR, "train_project_employee_matching.csv")
    df_match.to_csv(match_csv, index=False)
    print(f" -> Generated train_project_employee_matching.csv ({len(df_match)} ML training rows)")

    # 3. Generate ML Dataset 2: Resume Screening & NLP Classification
    # Ideal for training NLP text classifiers, TF-IDF / BERT fine-tuning
    resumes_dir = os.path.join(os.path.dirname(__file__), "uploads")
    jobs = execute_query("SELECT * FROM job_postings", fetchall=True)
    job_map = {j["id"]: j for j in jobs}
    
    nlp_training_rows = []
    # Read existing candidates from DB
    candidates = execute_query("SELECT * FROM candidates", fetchall=True)
    for c in candidates:
        job = job_map.get(c["job_id"], {})
        nlp_training_rows.append({
            "candidate_id": c["id"],
            "job_title": job.get("title", ""),
            "target_discipline": job.get("target_discipline", ""),
            "degree": c.get("degree", ""),
            "resume_text": c.get("raw_resume_text", ""),
            "extracted_skills": c.get("extracted_skills", "[]"),
            "university_pedigree_score": c.get("university_score", 0.0),
            "skill_match_score": c.get("skill_match_score", 0.0),
            "total_fit_score": c.get("total_fit_score", 0.0),
            "screening_decision": "QUALIFIED" if c.get("total_fit_score", 0.0) >= 70.0 else "REJECT"
        })

    # Also augment with files in uploads directory if any
    for fname in os.listdir(resumes_dir):
        if fname.endswith(".txt"):
            fpath = os.path.join(resumes_dir, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            category = "AI & Data Science" if "ai" in fname.lower() else ("IoT & Robotics" if "iot" in fname.lower() else "Software Engineering")
            nlp_training_rows.append({
                "candidate_id": f"FILE_{fname}",
                "job_title": f"{category} Specialist",
                "target_discipline": category,
                "degree": "Bachelor of Engineering / Computer Science",
                "resume_text": content,
                "extracted_skills": "[]",
                "university_pedigree_score": 90.0,
                "skill_match_score": 85.0,
                "total_fit_score": 88.0,
                "screening_decision": "QUALIFIED"
            })

    df_nlp = pd.DataFrame(nlp_training_rows)
    nlp_csv = os.path.join(EXPORT_DIR, "train_resume_screening_nlp.csv")
    df_nlp.to_csv(nlp_csv, index=False)
    print(f" -> Generated train_resume_screening_nlp.csv ({len(df_nlp)} NLP training rows)")

    # 4. Generate ML Dataset 3: University Track Ratings Benchmark
    df_uni = pd.read_sql_query("""
        SELECT u.id as university_id, u.university_name, u.city_state, u.reputation_tier, u.accreditation,
               up.engineering_track, up.program_rating, up.notable_labs_or_curriculum
        FROM universities u
        JOIN university_programs up ON u.id = up.university_id
        ORDER BY u.reputation_tier, up.program_rating DESC
    """, conn)
    uni_csv = os.path.join(EXPORT_DIR, "train_university_track_benchmarks.csv")
    df_uni.to_csv(uni_csv, index=False)
    print(f" -> Generated train_university_track_benchmarks.csv ({len(df_uni)} benchmark rows)")

    print("\n========================================================")
    print(f" ✅ ALL KAGGLE DATASETS GENERATED IN: {EXPORT_DIR}")
    print("========================================================")

if __name__ == "__main__":
    export_all()
