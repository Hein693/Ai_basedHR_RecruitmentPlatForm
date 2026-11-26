import os
import json
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for, flash, session, jsonify
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from db import execute_query, get_active_db_type, init_db
import matcher
import resume_parser

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload directory exists
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

# -------------------------------------------------------------
# Context Processor & Auth Decorator
# -------------------------------------------------------------
@app.context_processor
def inject_global_vars():
    return {
        "active_db_type": get_active_db_type()
    }

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to access the HR portal.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


# -------------------------------------------------------------
# Authentication Routes
# -------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        user = execute_query("SELECT * FROM hr_users WHERE email = %s", (email,), fetchone=True)
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_email"] = user["email"]
            session["user_role"] = user["role"]
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid email or password. Please try again.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for("login"))


# -------------------------------------------------------------
# Dashboard Route
# -------------------------------------------------------------
@app.route("/")
@app.route("/dashboard")
@login_required
def dashboard():
    # Fetch Counts
    total_emp = execute_query("SELECT COUNT(*) AS cnt FROM employees", fetchone=True)["cnt"]
    avail_emp = execute_query("SELECT COUNT(*) AS cnt FROM employees WHERE current_availability_status = 'Available'", fetchone=True)["cnt"]
    total_proj = execute_query("SELECT COUNT(*) AS cnt FROM projects", fetchone=True)["cnt"]
    pending_proj = execute_query("SELECT COUNT(*) AS cnt FROM projects WHERE status = 'Pending'", fetchone=True)["cnt"]
    total_jobs = execute_query("SELECT COUNT(*) AS cnt FROM job_postings WHERE is_active = 1", fetchone=True)["cnt"]
    total_cand = execute_query("SELECT COUNT(*) AS cnt FROM candidates", fetchone=True)["cnt"]

    stats = {
        "total_employees": total_emp,
        "available_employees": avail_emp,
        "total_projects": total_proj,
        "pending_projects": pending_proj,
        "total_jobs": total_jobs,
        "total_candidates": total_cand
    }

    # Pending projects needing allocation
    pending_projects_list = execute_query("""
        SELECT p.*, c.client_name 
        FROM projects p
        JOIN clients c ON p.client_id = c.id
        WHERE p.status = 'Pending'
        ORDER BY p.deadline ASC LIMIT 5
    """, fetchall=True)

    # Skills distribution chart data
    skills_cats = execute_query("SELECT category, COUNT(*) as cnt FROM skills GROUP BY category", fetchall=True)
    skill_chart_labels = [row["category"] for row in skills_cats]
    skill_chart_values = [row["cnt"] for row in skills_cats]

    # University ratings chart data (Software & AI)
    top_unis = execute_query("""
        SELECT u.university_name,
               MAX(CASE WHEN up.engineering_track = 'Software Engineering' THEN up.program_rating ELSE 0 END) as se_rating,
               MAX(CASE WHEN up.engineering_track = 'AI & Data Science' THEN up.program_rating ELSE 0 END) as ai_rating
        FROM universities u
        LEFT JOIN university_programs up ON u.id = up.university_id
        GROUP BY u.id, u.university_name
        ORDER BY se_rating DESC LIMIT 6
    """, fetchall=True)

    uni_chart_labels = [u["university_name"] for u in top_unis]
    uni_chart_se = [float(u["se_rating"] or 0) for u in top_unis]
    uni_chart_ai = [float(u["ai_rating"] or 0) for u in top_unis]

    return render_template(
        "dashboard.html",
        stats=stats,
        pending_projects_list=pending_projects_list,
        skill_chart_labels=skill_chart_labels,
        skill_chart_values=skill_chart_values,
        uni_chart_labels=uni_chart_labels,
        uni_chart_se=uni_chart_se,
        uni_chart_ai=uni_chart_ai
    )


# -------------------------------------------------------------
# Project Management & AI Employee Allocation
# -------------------------------------------------------------
@app.route("/projects")
@login_required
def projects():
    all_projects = execute_query("""
        SELECT p.*, c.client_name,
               (SELECT COUNT(*) FROM project_assignments pa WHERE pa.project_id = p.id) as assigned_count
        FROM projects p
        JOIN clients c ON p.client_id = c.id
        ORDER BY p.created_at DESC
    """, fetchall=True)

    # Attach required skills to each project
    all_prs = execute_query("""
        SELECT prs.project_id, s.skill_name, prs.weight, prs.min_proficiency
        FROM project_required_skills prs
        JOIN skills s ON prs.skill_id = s.id
    """, fetchall=True)

    prs_map = {}
    for row in all_prs:
        prs_map.setdefault(row["project_id"], []).append(row)

    for p in all_projects:
        p["skills_list"] = prs_map.get(p["id"], [])

    clients = execute_query("SELECT id, client_name, industry FROM clients ORDER BY client_name", fetchall=True)
    all_skills = execute_query("SELECT id, skill_name, category FROM skills ORDER BY category, skill_name", fetchall=True)

    return render_template("projects.html", projects=all_projects, clients=clients, all_skills=all_skills)


@app.route("/projects/create", methods=["POST"])
@login_required
def create_project():
    client_id = request.form.get("client_id")
    new_client_name = request.form.get("new_client_name", "").strip()

    if not client_id and new_client_name:
        client_id = execute_query(
            "INSERT INTO clients (client_name, industry) VALUES (%s, %s)",
            (new_client_name, "General Industry"), commit=True, return_last_id=True
        )

    title = request.form.get("project_title", "").strip()
    desc = request.form.get("description", "").strip()
    domain = request.form.get("domain", "Software")
    budget = float(request.form.get("budget", 0.0))
    deadline = request.form.get("deadline")
    selected_skill_ids = request.form.getlist("skill_ids")

    project_id = execute_query("""
        INSERT INTO projects (client_id, project_title, description, domain, budget, deadline, status)
        VALUES (%s, %s, %s, %s, %s, %s, 'Pending')
    """, (client_id, title, desc, domain, budget, deadline), commit=True, return_last_id=True)

    # Insert required skills
    for s_id in selected_skill_ids:
        execute_query("""
            INSERT INTO project_required_skills (project_id, skill_id, weight, min_proficiency)
            VALUES (%s, %s, %s, %s)
        """, (project_id, s_id, 4, "Intermediate"), commit=True)

    flash(f"Project '{title}' registered successfully! Run the AI Matcher below to allocate staff.", "success")
    return redirect(url_for("project_match_view", project_id=project_id))


@app.route("/projects/<int:project_id>/match")
@login_required
def project_match_view(project_id):
    project = execute_query("""
        SELECT p.*, c.client_name 
        FROM projects p
        JOIN clients c ON p.client_id = c.id
        WHERE p.id = %s
    """, (project_id,), fetchone=True)

    if not project:
        flash("Project not found.", "error")
        return redirect(url_for("projects"))

    project_skills = execute_query("""
        SELECT prs.skill_id, s.skill_name, prs.weight, prs.min_proficiency
        FROM project_required_skills prs
        JOIN skills s ON prs.skill_id = s.id
        WHERE prs.project_id = %s
    """, (project_id,), fetchall=True)

    employees = execute_query("SELECT * FROM employees ORDER BY id", fetchall=True)
    all_emp_skills = execute_query("""
        SELECT es.employee_id, s.skill_name, es.proficiency_level, es.years_practiced
        FROM employee_skills es
        JOIN skills s ON es.skill_id = s.id
    """, fetchall=True)

    emp_skills_lookup = {}
    for es in all_emp_skills:
        emp_skills_lookup.setdefault(es["employee_id"], []).append(es)

    filter_available_only = (request.args.get("available_only") == "1")

    # Run Data Mining / Matching Algorithm
    ranked_candidates = matcher.rank_employees_for_project(
        employees, emp_skills_lookup, project, project_skills, filter_available_only=filter_available_only
    )

    # Generate balanced team recommendation
    recommended_team = matcher.recommend_balanced_team(ranked_candidates, target_size=3)

    # Current assignments
    assigned_records = execute_query("""
        SELECT pa.*, e.name, e.job_title 
        FROM project_assignments pa
        JOIN employees e ON pa.employee_id = e.id
        WHERE pa.project_id = %s
    """, (project_id,), fetchall=True)
    
    assigned_ids = {a["employee_id"] for a in assigned_records}

    return render_template(
        "project_match.html",
        project=project,
        project_skills=project_skills,
        ranked_candidates=ranked_candidates,
        recommended_team=recommended_team,
        assigned_employees=assigned_records,
        assigned_ids=assigned_ids
    )


@app.route("/projects/<int:project_id>/assign", methods=["POST"])
@login_required
def assign_employee(project_id):
    employee_id = request.form.get("employee_id")
    match_score = float(request.form.get("match_score", 0.0))

    try:
        execute_query("""
            INSERT INTO project_assignments (project_id, employee_id, match_score, assigned_role)
            VALUES (%s, %s, %s, 'Team Member')
        """, (project_id, employee_id, match_score), commit=True)

        # Update employee status to Busy if they were Available
        execute_query("""
            UPDATE employees SET current_availability_status = 'Busy'
            WHERE id = %s AND current_availability_status = 'Available'
        """, (employee_id,), commit=True)

        # Update project status to Assigned
        execute_query("UPDATE projects SET status = 'Assigned' WHERE id = %s", (project_id,), commit=True)
        flash("Employee successfully assigned to project!", "success")
    except Exception as e:
        flash(f"Assignment notice: {e}", "info")

    return redirect(url_for("project_match_view", project_id=project_id))


@app.route("/projects/<int:project_id>/assign_team", methods=["POST"])
@login_required
def assign_team(project_id):
    employee_ids = request.form.getlist("employee_ids")
    if not employee_ids:
        flash("No employees selected for team assignment.", "warning")
        return redirect(url_for("project_match_view", project_id=project_id))

    for e_id in employee_ids:
        try:
            execute_query("""
                INSERT INTO project_assignments (project_id, employee_id, match_score, assigned_role)
                VALUES (%s, %s, 90.0, 'Core Member')
            """, (project_id, e_id), commit=True)
            execute_query("""
                UPDATE employees SET current_availability_status = 'Busy'
                WHERE id = %s AND current_availability_status = 'Available'
            """, (e_id,), commit=True)
        except Exception:
            pass

    execute_query("UPDATE projects SET status = 'Assigned' WHERE id = %s", (project_id,), commit=True)
    flash(f"Successfully allocated balanced {len(employee_ids)}-person engineering team to this project!", "success")
    return redirect(url_for("project_match_view", project_id=project_id))


@app.route("/projects/<int:project_id>/unassign/<int:employee_id>", methods=["POST"])
@login_required
def unassign_employee(project_id, employee_id):
    execute_query("""
        DELETE FROM project_assignments WHERE project_id = %s AND employee_id = %s
    """, (project_id, employee_id), commit=True)

    # Check if employee has other projects; if not, set Available
    other_assignments = execute_query(
        "SELECT COUNT(*) as cnt FROM project_assignments WHERE employee_id = %s", (employee_id,), fetchone=True
    )["cnt"]
    if other_assignments == 0:
        execute_query("UPDATE employees SET current_availability_status = 'Available' WHERE id = %s", (employee_id,), commit=True)

    flash("Employee removed from project assignment.", "info")
    return redirect(url_for("project_match_view", project_id=project_id))


# -------------------------------------------------------------
# CV Screening & Recruitment Engine
# -------------------------------------------------------------
@app.route("/recruitment")
@login_required
def recruitment():
    jobs = execute_query("SELECT * FROM job_postings WHERE is_active = 1 ORDER BY created_at DESC", fetchall=True)
    if not jobs:
        flash("No active job postings found. Please seed or add a job opening.", "warning")
        return redirect(url_for("dashboard"))

    selected_job_id = request.args.get("job_id", type=int)
    if not selected_job_id:
        selected_job = jobs[0]
    else:
        selected_job = next((j for j in jobs if j["id"] == selected_job_id), jobs[0])

    # Parse job required skills for badges
    req_sk = selected_job.get("required_skills", "")
    selected_job["skills_list"] = [s.strip() for s in req_sk.split(",") if s.strip()]

    # Fetch candidates for this job
    candidates = execute_query("""
        SELECT c.*, u.university_name 
        FROM candidates c
        LEFT JOIN universities u ON c.university_id = u.id
        WHERE c.job_id = %s
        ORDER BY c.total_fit_score DESC, c.created_at DESC
    """, (selected_job["id"],), fetchall=True)

    return render_template(
        "recruitment.html",
        jobs=jobs,
        selected_job=selected_job,
        candidates=candidates
    )


@app.route("/recruitment/upload", methods=["POST"])
@login_required
def upload_resume():
    job_id = request.form.get("job_id", type=int)
    candidate_name = request.form.get("candidate_name", "").strip()
    pasted_text = request.form.get("resume_text", "").strip()
    
    job = execute_query("SELECT * FROM job_postings WHERE id = %s", (job_id,), fetchone=True)
    if not job:
        flash("Job posting not found.", "error")
        return redirect(url_for("recruitment"))

    resume_text = ""
    saved_filename = None

    # Handle file upload if present
    if "resume_file" in request.files:
        file = request.files["resume_file"]
        if file and file.filename != "":
            filename = secure_filename(file.filename)
            save_path = os.path.join(Config.UPLOAD_FOLDER, filename)
            file.save(save_path)
            saved_filename = filename
            resume_text = resume_parser.extract_text_from_file(save_path)

    # If file was empty or not text, use pasted text
    if not resume_text and pasted_text:
        resume_text = pasted_text

    if not resume_text:
        flash("Please provide either a valid resume file or paste resume text to evaluate.", "error")
        return redirect(url_for("recruitment", job_id=job_id))

    # Fetch master skills, universities, and programs
    master_skills_rows = execute_query("SELECT skill_name FROM skills", fetchall=True)
    master_skills = [r["skill_name"] for r in master_skills_rows]

    universities = execute_query("SELECT id, university_name, reputation_tier FROM universities", fetchall=True)
    uni_programs = execute_query("SELECT university_id, engineering_track, program_rating FROM university_programs", fetchall=True)

    # Run AI Candidate Evaluation Pipeline
    eval_result = resume_parser.evaluate_candidate(
        resume_text=resume_text,
        job_posting=job,
        master_skills=master_skills,
        universities=universities,
        uni_programs=uni_programs
    )

    full_name = candidate_name or eval_result["email"].split("@")[0].replace(".", " ").title()

    candidate_id = execute_query("""
        INSERT INTO candidates 
        (job_id, full_name, email, phone, university_id, degree, graduation_year,
         raw_resume_text, resume_file_path, extracted_skills, university_score,
         skill_match_score, total_fit_score, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        job_id, full_name, eval_result["email"], eval_result["phone"],
        eval_result["university_id"], eval_result["degree"], 2024,
        resume_text, saved_filename, json.dumps(eval_result["extracted_skills"]),
        eval_result["university_score"], eval_result["skill_match_score"],
        eval_result["total_fit_score"], eval_result["status"]
    ), commit=True, return_last_id=True)

    flash(f"Resume evaluated for '{full_name}'! Total Fit Score: {eval_result['total_fit_score']}%", "success")
    return redirect(url_for("candidate_detail", candidate_id=candidate_id))


@app.route("/candidates/<int:candidate_id>")
@login_required
def candidate_detail(candidate_id):
    candidate = execute_query("""
        SELECT c.*, u.university_name 
        FROM candidates c
        LEFT JOIN universities u ON c.university_id = u.id
        WHERE c.id = %s
    """, (candidate_id,), fetchone=True)

    if not candidate:
        flash("Candidate not found.", "error")
        return redirect(url_for("recruitment"))

    job = execute_query("SELECT * FROM job_postings WHERE id = %s", (candidate["job_id"],), fetchone=True)
    
    try:
        extracted_skills = json.loads(candidate.get("extracted_skills") or "[]")
    except Exception:
        extracted_skills = []

    req_skills_raw = job.get("required_skills", "")
    job_skills = [s.strip() for s in req_skills_raw.split(",") if s.strip()]

    ext_lower = {s.lower() for s in extracted_skills}
    matched_skills = [s for s in job_skills if s.lower() in ext_lower]
    missing_skills = [s for s in job_skills if s.lower() not in ext_lower]

    # Calculate contextual text similarity score for breakdown
    job_desc = f"{job.get('title', '')} {job.get('department', '')} {' '.join(job_skills)}"
    text_sim = resume_parser.calculate_text_similarity(job_desc, candidate.get("raw_resume_text") or "")
    candidate["text_similarity_score"] = round(text_sim * 100.0, 2)

    return render_template(
        "candidate_detail.html",
        candidate=candidate,
        job=job,
        extracted_skills_list=extracted_skills,
        matched_skills=matched_skills,
        missing_skills=missing_skills
    )


@app.route("/candidates/<int:candidate_id>/status", methods=["POST"])
@login_required
def update_candidate_status(candidate_id):
    new_status = request.form.get("status")
    execute_query("UPDATE candidates SET status = %s WHERE id = %s", (new_status, candidate_id), commit=True)
    flash(f"Candidate status updated to '{new_status}'.", "info")
    return redirect(request.referrer or url_for("recruitment"))


# -------------------------------------------------------------
# Internal Employees & Talent Matrix
# -------------------------------------------------------------
@app.route("/employees")
@login_required
def employees():
    emps = execute_query("SELECT * FROM employees ORDER BY name ASC", fetchall=True)
    
    # Skills mapping
    all_es = execute_query("""
        SELECT es.employee_id, s.skill_name, es.proficiency_level, es.years_practiced
        FROM employee_skills es
        JOIN skills s ON es.skill_id = s.id
        ORDER BY es.years_practiced DESC
    """, fetchall=True)

    skills_map = {}
    for es in all_es:
        skills_map.setdefault(es["employee_id"], []).append(es)

    # Active project assignments mapping
    all_pa = execute_query("""
        SELECT pa.employee_id, p.project_title
        FROM project_assignments pa
        JOIN projects p ON pa.project_id = p.id
    """, fetchall=True)

    pa_map = {}
    for pa in all_pa:
        pa_map.setdefault(pa["employee_id"], []).append(pa["project_title"])

    for emp in emps:
        emp["skills"] = skills_map.get(emp["id"], [])
        emp["active_projects"] = pa_map.get(emp["id"], [])

    all_skills = execute_query("SELECT id, skill_name, category FROM skills ORDER BY category, skill_name", fetchall=True)
    return render_template("employees.html", employees=emps, all_skills=all_skills)


@app.route("/employees/create", methods=["POST"])
@login_required
def create_employee():
    emp_code = request.form.get("emp_code", "").strip()
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    dept = request.form.get("department", "Software Engineering")
    job_title = request.form.get("job_title", "").strip()
    years_exp = float(request.form.get("years_experience", 0.0))
    avail = request.form.get("current_availability_status", "Available")
    bio = request.form.get("bio", "").strip()
    selected_skills = request.form.getlist("skills")

    try:
        emp_id = execute_query("""
            INSERT INTO employees (emp_code, name, email, department, job_title, years_experience, current_availability_status, performance_score, bio)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 4.00, %s)
        """, (emp_code, name, email, dept, job_title, years_exp, avail, bio), commit=True, return_last_id=True)

        for s_id in selected_skills:
            execute_query("""
                INSERT INTO employee_skills (employee_id, skill_id, proficiency_level, years_practiced)
                VALUES (%s, %s, 'Intermediate', %s)
            """, (emp_id, s_id, max(1.0, years_exp * 0.7)), commit=True)

        flash(f"Employee '{name}' ({emp_code}) added successfully!", "success")
    except Exception as e:
        flash(f"Error adding employee: {e}", "error")

    return redirect(url_for("employees"))


# -------------------------------------------------------------
# University Talent Analytics
# -------------------------------------------------------------
@app.route("/universities")
@login_required
def universities():
    unis = execute_query("SELECT * FROM universities ORDER BY reputation_tier ASC, university_name ASC", fetchall=True)
    progs = execute_query("SELECT * FROM university_programs", fetchall=True)

    prog_map = {}
    labs_map = {}
    for p in progs:
        u_id = p["university_id"]
        prog_map.setdefault(u_id, {})[p["engineering_track"]] = float(p["program_rating"])
        if p.get("notable_labs_or_curriculum"):
            labs_map.setdefault(u_id, []).append(p["notable_labs_or_curriculum"])

    for u in unis:
        u["tracks"] = prog_map.get(u["id"], {})
        u["labs_summary"] = " &bull; ".join(labs_map.get(u["id"], ["Standard engineering curriculum"]))

    # Prepare chart arrays
    uni_chart_names = [u["university_name"] for u in unis]
    uni_chart_se = [u["tracks"].get("Software Engineering", 0.0) for u in unis]
    uni_chart_hw = [u["tracks"].get("Hardware/ECE", 0.0) for u in unis]
    uni_chart_ai = [u["tracks"].get("AI & Data Science", 0.0) for u in unis]
    uni_chart_iot = [u["tracks"].get("IoT & Robotics", 0.0) for u in unis]

    return render_template(
        "universities.html",
        universities=unis,
        uni_chart_names=uni_chart_names,
        uni_chart_se=uni_chart_se,
        uni_chart_hw=uni_chart_hw,
        uni_chart_ai=uni_chart_ai,
        uni_chart_iot=uni_chart_iot
    )


# -------------------------------------------------------------
# Application Startup
# -------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    print("Nexus Recruitment AI Server running on http://127.0.0.1:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
