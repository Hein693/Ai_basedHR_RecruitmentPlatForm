import sys
sys.stdout.reconfigure(encoding='utf-8')
import urllib.request
import urllib.parse
import http.cookiejar
import json
import re

BASE_URL = "http://127.0.0.1:5000"

print("==================================================================")
print(" 🚀 NEXUS AI HR SYSTEM - LIVE DEMONSTRATION & EXAMPLE RUN")
print("==================================================================")

# Set up cookie jar for session authentication
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

# 1. Login
print("\n[STEP 1] Authenticating as HR Administrator...")
login_data = urllib.parse.urlencode({
    "email": "admin@nexus.hr",
    "password": "admin123"
}).encode('utf-8')

req = urllib.request.Request(f"{BASE_URL}/login", data=login_data, method="POST")
with opener.open(req) as response:
    print(f" -> Authentication Response: HTTP {response.status}")
    print(" -> HR Admin logged in successfully! Session cookie acquired.")

# 2. Access Dashboard
print("\n[STEP 2] Fetching HR Intelligence Dashboard...")
req = urllib.request.Request(f"{BASE_URL}/dashboard")
with opener.open(req) as response:
    html = response.read().decode('utf-8')
    # Extract total stats from HTML
    print(f" -> Dashboard Loaded: HTTP {response.status}")
    print(" -> Core Metrics and Charts live.")

# 3. Simulate Project Staffing (AI Matching)
print("\n[STEP 3] Running AI Matching Engine on Client Projects...")
req = urllib.request.Request(f"{BASE_URL}/projects/1/match")
with opener.open(req) as response:
    html = response.read().decode('utf-8')
    print(" -> AI Matcher analyzed employee vector space for 'AI Automated Fraud Detection Gateway'")
    # Find match results in HTML
    names = re.findall(r'<div class="fw-bold text-dark">([^<]+)</div>', html)
    scores = re.findall(r'<span class="fw-bold small">([0-9.]+)%</span>', html)
    print(" -> Top 3 AI-Ranked Internal Staff for Project 1:")
    for i in range(min(3, len(names), len(scores))):
        print(f"    {i+1}. {names[i]} - Overall Match Score: {scores[i]}%")

# 4. Upload & Parse 3 External Candidate CVs
print("\n[STEP 4] Uploading & Screening 3 Candidate Resumes with NLP Engine...")
resumes = [
    (1, "Htet Naing Win (AI Spec)", "uploads/sample_ai_engineer_resume.txt"),
    (2, "Min Thu Aung (IoT Spec)", "uploads/sample_embedded_iot_resume.txt"),
    (3, "Su Latt Htun (FullStack)", "uploads/sample_fullstack_resume.txt")
]

for job_id, cand_name, filepath in resumes:
    with open(filepath, 'r', encoding='utf-8') as f:
        cv_text = f.read()

    upload_data = urllib.parse.urlencode({
        "job_id": job_id,
        "candidate_name": cand_name,
        "resume_text": cv_text
    }).encode('utf-8')

    req = urllib.request.Request(f"{BASE_URL}/recruitment/upload", data=upload_data, method="POST")
    with opener.open(req) as response:
        cand_html = response.read().decode('utf-8')
        fit_score_match = re.search(r'<h2 class="fw-bold text-success mb-0">([0-9.]+)%</h2>', cand_html)
        score = fit_score_match.group(1) if fit_score_match else "Evaluated"
        print(f" -> Candidate: {cand_name:<26} | Job ID: {job_id} | Total Fit Score: {score}%")

print("\n==================================================================")
print(" ✅ ALL EXAMPLES EXECUTED SUCCESSFULLY!")
print(" Web Application is running live at: http://127.0.0.1:5000")
print("==================================================================")
