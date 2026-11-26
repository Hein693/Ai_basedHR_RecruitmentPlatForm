import sys
import os
import unittest
import json

# Ensure UTF-8 output on Windows
sys.stdout.reconfigure(encoding='utf-8')

import config
import db
import matcher
import resume_parser
import app as flask_app


class TestDatabaseIntegrity(unittest.TestCase):
    """Verifies database tables, connection fallback, and seed data existence."""

    def test_01_database_connection_and_engine(self):
        conn, db_type = db.get_connection()
        self.assertIsNotNone(conn)
        self.assertIn(db_type, ("mysql", "sqlite"))
        conn.close()

    def test_02_all_twelve_tables_exist(self):
        expected_tables = [
            "hr_users", "skills", "employees", "employee_skills",
            "clients", "projects", "project_required_skills", "project_assignments",
            "universities", "university_programs", "job_postings", "candidates"
        ]
        active_engine = db.get_active_db_type()
        if active_engine == "sqlite":
            rows = db.execute_query("SELECT name FROM sqlite_master WHERE type='table'", fetchall=True)
            existing_tables = [r["name"] for r in rows]
        else:
            rows = db.execute_query("SHOW TABLES", fetchall=True)
            existing_tables = [list(r.values())[0] for r in rows]

        for table in expected_tables:
            self.assertIn(table, existing_tables, f"Table '{table}' is missing from database!")

    def test_03_seed_data_counts(self):
        # Employees count >= 20
        emp_cnt = db.execute_query("SELECT COUNT(*) AS cnt FROM employees", fetchone=True)["cnt"]
        self.assertGreaterEqual(emp_cnt, 20, "Expected at least 20 seeded employees.")

        # Universities count >= 10
        uni_cnt = db.execute_query("SELECT COUNT(*) AS cnt FROM universities", fetchone=True)["cnt"]
        self.assertGreaterEqual(uni_cnt, 10, "Expected at least 10 seeded universities.")

        # Projects count >= 5
        proj_cnt = db.execute_query("SELECT COUNT(*) AS cnt FROM projects", fetchone=True)["cnt"]
        self.assertGreaterEqual(proj_cnt, 5, "Expected at least 5 seeded projects.")

        # Job postings count >= 3
        job_cnt = db.execute_query("SELECT COUNT(*) AS cnt FROM job_postings", fetchone=True)["cnt"]
        self.assertGreaterEqual(job_cnt, 3, "Expected at least 3 seeded job postings.")

        # Master skills count >= 30
        skill_cnt = db.execute_query("SELECT COUNT(*) AS cnt FROM skills", fetchone=True)["cnt"]
        self.assertGreaterEqual(skill_cnt, 30, "Expected at least 30 master skills.")


class TestDataMiningAlgorithms(unittest.TestCase):
    """Unit tests for Cosine Similarity, MCDA/TOPSIS, and Team Optimization."""

    def test_01_cosine_similarity_math(self):
        # Identical vectors -> Cosine Sim = 1.0
        v1 = {"python": 5.0, "sql": 3.0}
        v2 = {"python": 5.0, "sql": 3.0}
        sim = matcher.calculate_cosine_similarity(v1, v2)
        self.assertAlmostEqual(sim, 1.0, places=4)

        # Orthogonal vectors (no common skills) -> Cosine Sim = 0.0
        v3 = {"verilog": 4.0}
        sim_ortho = matcher.calculate_cosine_similarity(v1, v3)
        self.assertEqual(sim_ortho, 0.0)

        # Empty vector -> 0.0
        self.assertEqual(matcher.calculate_cosine_similarity({}, {}), 0.0)

    def test_02_skill_vectors_computation(self):
        proj_skills = [
            {"skill_name": "Python", "weight": 5, "min_proficiency": "Expert"},
            {"skill_name": "Docker", "weight": 3, "min_proficiency": "Intermediate"}
        ]
        emp_skills = [
            {"skill_name": "Python", "proficiency_level": "Expert", "years_practiced": 4.0},
            {"skill_name": "React", "proficiency_level": "Intermediate", "years_practiced": 2.0}
        ]
        p_vec, e_vec = matcher.compute_skill_vectors(proj_skills, emp_skills)
        
        self.assertIn("python", p_vec)
        self.assertIn("docker", p_vec)
        self.assertIn("python", e_vec)
        self.assertIn("react", e_vec)
        self.assertGreater(e_vec["python"], 0)

    def test_03_mcda_matching_and_weights(self):
        employee = {
            "id": 1,
            "emp_code": "TEST01",
            "name": "Test Senior Engineer",
            "department": "AI / R&D",
            "job_title": "AI Architect",
            "years_experience": 8.0,
            "performance_score": 5.0,
            "current_availability_status": "Available"
        }
        emp_skills = [
            {"skill_name": "Python", "proficiency_level": "Expert", "years_practiced": 6.0},
            {"skill_name": "PyTorch", "proficiency_level": "Expert", "years_practiced": 5.0}
        ]
        project = {"id": 1, "project_title": "AI Vision"}
        proj_skills = [
            {"skill_name": "Python", "weight": 5, "min_proficiency": "Expert"},
            {"skill_name": "PyTorch", "weight": 5, "min_proficiency": "Expert"}
        ]

        result = matcher.match_employee_to_project(employee, emp_skills, project, proj_skills)
        self.assertGreaterEqual(result["final_match_score"], 90.0)
        self.assertEqual(len(result["matched_skills"]), 2)
        self.assertEqual(len(result["missing_skills"]), 0)

    def test_04_balanced_team_recommendation(self):
        mock_candidates = [
            {"employee_id": 1, "name": "Lead Senior", "years_experience": 7.0, "final_match_score": 88.0, "availability": "Available"},
            {"employee_id": 2, "name": "Mid Dev A", "years_experience": 3.5, "final_match_score": 75.0, "availability": "Available"},
            {"employee_id": 3, "name": "Mid Dev B", "years_experience": 2.5, "final_match_score": 70.0, "availability": "Available"},
            {"employee_id": 4, "name": "Busy Guy", "years_experience": 6.0, "final_match_score": 85.0, "availability": "Busy"}
        ]
        team_rec = matcher.recommend_balanced_team(mock_candidates, target_size=3)
        self.assertEqual(team_rec["team_size"], 3)
        team_names = [m["name"] for m in team_rec["team"]]
        self.assertIn("Lead Senior", team_names)
        self.assertNotIn("Busy Guy", team_names)


class TestNLPResumeParser(unittest.TestCase):
    """Unit tests for Regex, Entity Recognition, Skill Matching, and University Scoring."""

    def test_01_regex_entity_extraction(self):
        sample_text = """
        John Doe
        Email: john.doe@cybermail.org
        Phone: +95 9 123 456 789
        Degree: Master of Science in Computer Science
        Experience: 4.5 years of industry experience
        """
        email = resume_parser.extract_email(sample_text)
        phone = resume_parser.extract_phone(sample_text)
        exp = resume_parser.extract_years_experience(sample_text)
        deg = resume_parser.extract_degree(sample_text)

        self.assertEqual(email, "john.doe@cybermail.org")
        self.assertIsNotNone(phone)
        self.assertEqual(exp, 4.5)
        self.assertEqual(deg, "Master of Science")

    def test_02_boundary_safe_skill_extraction(self):
        master_skills = ["C", "C++", "Java", "JavaScript", "Python", "Go"]
        # Text contains "Candidate", "Java", and "Python", but NOT standalone "C" or "JavaScript"
        resume_text = "I am a qualified Candidate who loves Java and Python programming."
        
        extracted = resume_parser.extract_skills_from_text(resume_text, master_skills)
        self.assertIn("Java", extracted)
        self.assertIn("Python", extracted)
        self.assertNotIn("C", extracted, "False positive: 'C' matched inside 'Candidate'!")
        self.assertNotIn("JavaScript", extracted, "False positive: 'JavaScript' matched inside 'Java'!")

    def test_03_university_detection_and_pedigree_scoring(self):
        unis = [
            {"id": 1, "university_name": "University of Information Technology (UIT)", "reputation_tier": "Tier 1"},
            {"id": 2, "university_name": "Yangon Technological University (YTU)", "reputation_tier": "Tier 1"}
        ]
        uni_programs = [
            {"university_id": 1, "engineering_track": "AI & Data Science", "program_rating": 4.9},
            {"university_id": 2, "engineering_track": "Hardware/ECE", "program_rating": 4.9}
        ]

        text = "Graduated with honors from University of Information Technology (UIT)."
        detected = resume_parser.detect_university(text, unis)
        self.assertIsNotNone(detected)
        self.assertEqual(detected["university_name"], "University of Information Technology (UIT)")

        pedigree = resume_parser.evaluate_university_pedigree(
            university_id=1,
            target_discipline="AI & Data Science",
            uni_programs=uni_programs,
            tier="Tier 1"
        )
        self.assertGreaterEqual(pedigree, 90.0)

    def test_04_full_candidate_evaluation_pipeline(self):
        text = resume_parser.extract_text_from_file("uploads/sample_ai_engineer_resume.txt")
        self.assertGreater(len(text), 100)

        job = db.execute_query("SELECT * FROM job_postings WHERE target_discipline = 'AI & Data Science' LIMIT 1", fetchone=True)
        master_skills = [r["skill_name"] for r in db.execute_query("SELECT skill_name FROM skills", fetchall=True)]
        unis = db.execute_query("SELECT id, university_name, reputation_tier FROM universities", fetchall=True)
        uni_progs = db.execute_query("SELECT university_id, engineering_track, program_rating FROM university_programs", fetchall=True)

        res = resume_parser.evaluate_candidate(text, job, master_skills, unis, uni_progs)
        self.assertIn("htet.naing.win@gmail.com", res["email"])
        self.assertGreaterEqual(res["total_fit_score"], 70.0)
        self.assertIn("Python", res["matched_job_skills"])
        self.assertIn("PyTorch", res["matched_job_skills"])


class TestFlaskWebRoutes(unittest.TestCase):
    """End-to-end integration tests for Flask web routes, authentication, and actions."""

    def setUp(self):
        flask_app.app.config["TESTING"] = True
        self.client = flask_app.app.test_client()

    def test_01_unauthenticated_redirects(self):
        protected_endpoints = ["/dashboard", "/projects", "/recruitment", "/employees", "/universities"]
        for endpoint in protected_endpoints:
            res = self.client.get(endpoint)
            self.assertEqual(res.status_code, 302, f"Endpoint '{endpoint}' must require authentication!")
            self.assertIn("/login", res.headers.get("Location", ""))

    def test_02_login_and_logout_flow(self):
        # 1. Invalid login
        res_bad = self.client.post("/login", data={"email": "admin@nexus.hr", "password": "wrong_password"})
        self.assertEqual(res_bad.status_code, 200)
        self.assertIn(b"Invalid email or password", res_bad.data)

        # 2. Valid login
        res_good = self.client.post("/login", data={"email": "admin@nexus.hr", "password": "admin123"}, follow_redirects=True)
        self.assertEqual(res_good.status_code, 200)
        self.assertIn(b"HR Intelligence Dashboard", res_good.data)

        # 3. Logout
        res_logout = self.client.get("/logout", follow_redirects=True)
        self.assertEqual(res_logout.status_code, 200)
        self.assertIn(b"Sign In to HR Portal", res_logout.data)

    def test_03_authenticated_core_views(self):
        # Establish session
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user_name"] = "Sarah Jenkins"
            sess["user_email"] = "admin@nexus.hr"
            sess["user_role"] = "HR Admin"

        # Check views load successfully (HTTP 200)
        routes = [
            ("/dashboard", b"Internal Employees"),
            ("/projects", b"Client Projects"),
            ("/projects/1/match", b"AI Talent & Project Allocation Engine"),
            ("/recruitment", b"AI Resume Screening"),
            ("/employees", b"Internal Engineering Talent Pool"),
            ("/universities", b"Local University Engineering Ratings")
        ]
        for route, expected_text in routes:
            res = self.client.get(route)
            self.assertEqual(res.status_code, 200, f"Route '{route}' failed to return 200 OK.")
            self.assertIn(expected_text, res.data, f"Route '{route}' missing expected content.")

    def test_04_project_matching_and_assignment_actions(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user_name"] = "HR Admin"

        # 1. Test Single Assignment
        assign_res = self.client.post("/projects/1/assign", data={"employee_id": 1, "match_score": 85.0}, follow_redirects=True)
        self.assertEqual(assign_res.status_code, 200)
        self.assertIn(b"assigned", assign_res.data.lower())

        # 2. Test Unassign
        unassign_res = self.client.post("/projects/1/unassign/1", follow_redirects=True)
        self.assertEqual(unassign_res.status_code, 200)

    def test_05_resume_upload_and_status_update(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1
            sess["user_name"] = "HR Admin"

        # Read sample resume content
        sample_path = os.path.join(config.Config.UPLOAD_FOLDER, "sample_fullstack_resume.txt")
        with open(sample_path, "r", encoding="utf-8") as f:
            cv_text = f.read()

        # Submit upload
        upload_res = self.client.post("/recruitment/upload", data={
            "job_id": 3,
            "candidate_name": "Integration Test Candidate",
            "resume_text": cv_text
        }, follow_redirects=True)
        
        self.assertEqual(upload_res.status_code, 200)
        self.assertIn(b"Candidate Deep Fit Analysis", upload_res.data)

        # Update candidate status
        cand = db.execute_query("SELECT id FROM candidates WHERE full_name = 'Integration Test Candidate' ORDER BY id DESC LIMIT 1", fetchone=True)
        self.assertIsNotNone(cand)
        status_res = self.client.post(f"/candidates/{cand['id']}/status", data={"status": "Interview"}, follow_redirects=True)
        self.assertEqual(status_res.status_code, 200)


def run_all_tests():
    print("=======================================================================")
    print(" 🧪 RUNNING COMPLETE TEST SUITE FOR NEXUS AI HR SYSTEM")
    print("=======================================================================")
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestDatabaseIntegrity))
    suite.addTests(loader.loadTestsFromTestCase(TestDataMiningAlgorithms))
    suite.addTests(loader.loadTestsFromTestCase(TestNLPResumeParser))
    suite.addTests(loader.loadTestsFromTestCase(TestFlaskWebRoutes))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n=======================================================================")
    if result.wasSuccessful():
        print(f" ✅ ALL {result.testsRun} TESTS PASSED CLEANLY (100% SUCCESS)!")
    else:
        print(f" ❌ TESTS FAILED: {len(result.failures)} failures, {len(result.errors)} errors")
    print("=======================================================================")
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
