import os
import json
from werkzeug.security import generate_password_hash
from db import execute_query, init_db

def seed_all():
    print("[Seed] Initializing database tables...")
    init_db()

    # 1. Seed HR Admin User
    admin_email = "admin@nexus.hr"
    existing_user = execute_query("SELECT id FROM hr_users WHERE email = %s", (admin_email,), fetchone=True)
    if not existing_user:
        hashed_pw = generate_password_hash("admin123")
        execute_query(
            "INSERT INTO hr_users (full_name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
            ("Sarah Jenkins (Chief Talent Officer)", admin_email, hashed_pw, "HR Admin"),
            commit=True
        )
        print("[Seed] Created default HR Administrator: admin@nexus.hr (password: admin123)")

    # 2. Master Skills Dictionary
    skills_data = [
        # Software Engineering
        ("Python", "Software"), ("JavaScript", "Software"), ("TypeScript", "Software"),
        ("React", "Software"), ("Node.js", "Software"), ("Django", "Software"),
        ("Flask", "Software"), ("FastAPI", "Software"), ("Java", "Software"),
        ("Spring Boot", "Software"), ("C#", "Software"), (".NET Core", "Software"),
        ("SQL / MySQL", "Software"), ("PostgreSQL", "Software"), ("Docker", "Software"),
        ("Kubernetes", "Software"), ("AWS / Cloud", "Software"), ("Git / CI/CD", "Software"),
        ("REST APIs", "Software"), ("GraphQL", "Software"),
        
        # AI & Data Science
        ("Machine Learning", "AI"), ("Deep Learning", "AI"), ("PyTorch", "AI"),
        ("TensorFlow", "AI"), ("Scikit-Learn", "AI"), ("Natural Language Processing", "AI"),
        ("Computer Vision", "AI"), ("Large Language Models", "AI"), ("Pandas / NumPy", "AI"),
        ("Data Mining", "AI"), ("Feature Engineering", "AI"),
        
        # Hardware & Embedded
        ("Embedded C/C++", "Hardware"), ("ARM Architecture", "Hardware"), ("PCB Design", "Hardware"),
        ("FPGA / Verilog", "Hardware"), ("Microcontrollers (STM32/ESP32)", "Hardware"),
        ("Circuit Analysis", "Hardware"), ("Oscilloscope & Debugging", "Hardware"),
        
        # IoT & Robotics
        ("IoT Protocols (MQTT/CoAP)", "IoT"), ("Raspberry Pi", "IoT"), ("ROS / Robotics", "IoT"),
        ("Sensor Interfacing", "IoT"), ("BLE / Zigbee", "IoT"), ("Edge Computing", "IoT"),
        
        # Soft Skills
        ("Project Management", "Soft Skills"), ("Agile / Scrum", "Soft Skills"),
        ("Technical Leadership", "Soft Skills"), ("Client Communication", "Soft Skills")
    ]

    for s_name, s_cat in skills_data:
        try:
            execute_query("INSERT INTO skills (skill_name, category) VALUES (%s, %s)", 
                          (s_name, s_cat), commit=True)
        except Exception:
            pass
    print("[Seed] Populated master skills ontology.")

    # 3. Local Universities & Program Specializations
    universities_data = [
        ("Technological University of Yangon", "Yangon", "Tier 1", "Engineering Council Accredited"),
        ("University of Technology (Yatanarpon Cyber City) - UTYCC", "Pyin Oo Lwin", "Tier 1", "National Center of Excellence ICT"),
        ("Yangon Technological University (YTU)", "Yangon", "Tier 1", "ISO 9001 / International ABET"),
        ("University of Information Technology (UIT)", "Yangon", "Tier 1", "ASEAN University Network"),
        ("Mandalay Technological University (MTU)", "Mandalay", "Tier 1", "National Engineering Board"),
        ("University of Computer Studies, Yangon (UCSY)", "Yangon", "Tier 1", "Center of Excellence IT"),
        ("University of Computer Studies, Mandalay (UCSM)", "Mandalay", "Tier 2", "Ministry of Science & Tech"),
        ("Technological University of Thanlyin", "Thanlyin", "Tier 2", "National Technical Board"),
        ("Myanmar Institute of Information Technology (MIIT)", "Mandalay", "Tier 1", "India-Myanmar Partnership"),
        ("West Yangon Technological University (WYTU)", "Yangon", "Tier 2", "Engineering Division Accredited"),
        ("National Cyber University of Technology", "Online/Regional", "Tier 3", "Distance Education Council")
    ]

    uni_id_map = {}
    for u_name, city, tier, accred in universities_data:
        existing = execute_query("SELECT id FROM universities WHERE university_name = %s", (u_name,), fetchone=True)
        if not existing:
            u_id = execute_query(
                "INSERT INTO universities (university_name, city_state, reputation_tier, accreditation) VALUES (%s, %s, %s, %s)",
                (u_name, city, tier, accred), commit=True, return_last_id=True
            )
            uni_id_map[u_name] = u_id
        else:
            uni_id_map[u_name] = existing["id"]

    # Engineering Track Ratings (1.0 to 5.0)
    # Tracks: 'Software Engineering', 'Hardware/ECE', 'AI & Data Science', 'IoT & Robotics'
    program_ratings = [
        ("Yangon Technological University (YTU)", [
            ("Software Engineering", 4.6, "High-performance computing lab"),
            ("Hardware/ECE", 4.9, "State-of-the-art VLSI and Microelectronics lab"),
            ("AI & Data Science", 4.4, "Applied Math & Machine Learning center"),
            ("IoT & Robotics", 4.8, "Mechatronics and Industrial Automation center")
        ]),
        ("University of Technology (Yatanarpon Cyber City) - UTYCC", [
            ("Software Engineering", 4.85, "Cyber security and enterprise software lab"),
            ("AI & Data Science", 4.75, "Applied machine intelligence and data analytics lab"),
            ("Hardware/ECE", 4.60, "Embedded microelectronics and digital signal processing"),
            ("IoT & Robotics", 4.50, "Smart sensor networks and robotics automation testbed")
        ]),
        ("University of Information Technology (UIT)", [
            ("Software Engineering", 5.0, "Software engineering center of excellence"),
            ("Hardware/ECE", 3.8, "Basic computer architecture labs"),
            ("AI & Data Science", 4.9, "High-performance Deep Learning cluster"),
            ("IoT & Robotics", 4.3, "Smart city sensor network testbed")
        ]),
        ("University of Computer Studies, Yangon (UCSY)", [
            ("Software Engineering", 4.8, "Enterprise systems and database research group"),
            ("Hardware/ECE", 3.5, "Network hardware simulation lab"),
            ("AI & Data Science", 4.7, "Natural Language Processing lab for regional languages"),
            ("IoT & Robotics", 4.1, "Distributed IoT sensing lab")
        ]),
        ("Myanmar Institute of Information Technology (MIIT)", [
            ("Software Engineering", 4.7, "Curriculum modelled after IIIT Bangalore"),
            ("Hardware/ECE", 4.5, "Modern Embedded Systems and FPGA lab"),
            ("AI & Data Science", 4.6, "Data Analytics and Cloud Lab"),
            ("IoT & Robotics", 4.6, "Robotics & Autonomous systems lab")
        ]),
        ("Mandalay Technological University (MTU)", [
            ("Software Engineering", 4.3, "IT application center"),
            ("Hardware/ECE", 4.7, "Telecommunications & RF hardware testing facility"),
            ("AI & Data Science", 4.0, "Predictive maintenance algorithms lab"),
            ("IoT & Robotics", 4.7, "Robotics and Control Systems research lab")
        ]),
        ("Technological University of Yangon", [
            ("Software Engineering", 4.1, "Practical software development unit"),
            ("Hardware/ECE", 4.4, "Electronic instrumentation laboratory"),
            ("AI & Data Science", 3.8, "Foundational data analysis coursework"),
            ("IoT & Robotics", 4.3, "Microcontroller & sensor fabrication lab")
        ]),
        ("University of Computer Studies, Mandalay (UCSM)", [
            ("Software Engineering", 4.4, "Web and mobile systems laboratory"),
            ("Hardware/ECE", 3.6, "Hardware fundamentals facility"),
            ("AI & Data Science", 4.2, "Agricultural data analytics unit"),
            ("IoT & Robotics", 3.9, "Agricultural IoT monitoring stations")
        ]),
        ("Technological University of Thanlyin", [
            ("Software Engineering", 3.9, "Modern web application lab"),
            ("Hardware/ECE", 4.2, "Industrial electronics lab"),
            ("AI & Data Science", 3.5, "Basic machine learning curriculum"),
            ("IoT & Robotics", 4.1, "Automotive electronics and IoT lab")
        ]),
        ("West Yangon Technological University (WYTU)", [
            ("Software Engineering", 3.8, "Computer network training center"),
            ("Hardware/ECE", 4.3, "Power electronics & circuit design lab"),
            ("AI & Data Science", 3.4, "Data processing fundamentals"),
            ("IoT & Robotics", 4.0, "Automation test benches")
        ]),
        ("National Cyber University of Technology", [
            ("Software Engineering", 3.5, "Online coding curriculum"),
            ("Hardware/ECE", 2.8, "Virtual simulator hardware lab"),
            ("AI & Data Science", 3.6, "Data science cloud sandbox"),
            ("IoT & Robotics", 3.0, "Remote embedded kits")
        ])
    ]

    for uni_name, tracks in program_ratings:
        u_id = uni_id_map.get(uni_name)
        if u_id:
            for track_name, score, notes in tracks:
                try:
                    execute_query(
                        """INSERT INTO university_programs 
                           (university_id, engineering_track, program_rating, notable_labs_or_curriculum)
                           VALUES (%s, %s, %s, %s)""",
                        (u_id, track_name, score, notes), commit=True
                    )
                except Exception:
                    pass
    print("[Seed] Populated university engineering track ratings.")

    # 4. Realistic Internal Employees (22 Staff Members)
    employees_data = [
        ("EMP001", "Aung Kyaw Thu", "aung.kt@nexus.com", "AI / R&D", "Senior AI Engineer", 6.5, "Available", 4.90,
         "Specialist in PyTorch, Computer Vision, and Transformer architectures. 6+ years in deep learning deployment."),
        ("EMP002", "Lin Myat Noe", "lin.mn@nexus.com", "Software Engineering", "Full Stack Tech Lead", 7.0, "Available", 4.85,
         "Full-stack architect with Python, React, and Kubernetes expertise. Experienced in scalable microservices."),
        ("EMP003", "Zayar Min", "zayar.m@nexus.com", "Hardware & Embedded", "Embedded Systems Lead", 8.0, "Available", 4.95,
         "Firmware and hardware design expert. STM32, ARM, FPGA, and RTOS development for industrial controllers."),
        ("EMP004", "Thandar Win", "thandar.w@nexus.com", "IoT & Robotics", "IoT Solutions Architect", 5.5, "Partial", 4.70,
         "Industrial IoT architect specializing in MQTT, Edge AI, sensor fusion, and Raspberry Pi/ESP32 gateways."),
        ("EMP005", "Kyaw Zin Htet", "kyaw.zh@nexus.com", "AI / R&D", "Machine Learning Engineer", 3.5, "Available", 4.60,
         "Focused on predictive models, scikit-learn, Feature Engineering, and NLP text classification pipelines."),
        ("EMP006", "Hnin Nway Oo", "hnin.no@nexus.com", "Software Engineering", "Backend Engineer", 4.0, "Busy", 4.50,
         "Python, FastAPI, and PostgreSQL developer specializing in REST API performance and database tuning."),
        ("EMP007", "Min Khant Zaw", "min.kz@nexus.com", "Hardware & Embedded", "Firmware Engineer", 3.0, "Available", 4.30,
         "Embedded C/C++, PCB design, circuit debugging, and BLE protocol implementation for wearable devices."),
        ("EMP008", "May Phyo Thu", "may.pt@nexus.com", "Software Engineering", "Frontend Engineer", 3.2, "Available", 4.40,
         "Modern React, TypeScript, TailwindCSS developer with strong responsive UI/UX and data dashboard skills."),
        ("EMP009", "Pyae Sone Aung", "pyae.sa@nexus.com", "DevOps & Cloud", "DevOps Engineer", 4.5, "Available", 4.75,
         "Docker, Kubernetes, AWS, and Git CI/CD automation. Ensures zero-downtime microservice deployments."),
        ("EMP010", "Wai Yan Moe", "wai.ym@nexus.com", "IoT & Robotics", "Robotics Systems Engineer", 4.0, "Available", 4.65,
         "ROS (Robot Operating System), sensor interfacing (LiDAR, ultrasonic), and autonomous navigation."),
        ("EMP011", "Aye Chan Myae", "aye.cm@nexus.com", "Software Engineering", "Senior Backend Developer", 6.0, "Partial", 4.80,
         "Django, Flask, Redis, and high-concurrency database architecture with MySQL and PostgreSQL."),
        ("EMP012", "Ko Ko Naing", "koko.n@nexus.com", "QA & Testing", "QA Automation Engineer", 3.5, "Available", 4.25,
         "Automated test suites, Selenium, PyTest, and API regression testing for enterprise platforms."),
        ("EMP013", "Thet Htar San", "thet.hs@nexus.com", "AI / R&D", "Data Scientist", 4.0, "Available", 4.70,
         "Data mining, statistical testing, customer segmentation, and recommendation system modeling with Pandas."),
        ("EMP014", "Kaung Myat Hein", "kaung.mh@nexus.com", "Hardware & Embedded", "Hardware QA Engineer", 2.5, "Available", 4.10,
         "Oscilloscope testing, environmental stress testing, and microcontroller validation testing."),
        ("EMP015", "Su Myat Mon", "su.mm@nexus.com", "Software Engineering", "Junior Web Developer", 1.5, "Available", 4.20,
         "JavaScript, React, HTML/CSS, and REST APIs. Quick learner with university honors in software engineering."),
        ("EMP016", "Nanda Kyaw", "nanda.k@nexus.com", "IoT & Robotics", "Junior IoT Developer", 2.0, "Available", 4.35,
         "Sensor networks, MQTT broker setup, Node-RED, and ESP8266/ESP32 firmware integration."),
        ("EMP017", "Ei Thandar Phoo", "ei.tp@nexus.com", "Software Engineering", "Full Stack Developer", 4.5, "Available", 4.65,
         "Node.js, React, TypeScript, and MongoDB/MySQL. Builds real-time dashboards and collaboration tools."),
        ("EMP018", "Yan Naing Soe", "yan.ns@nexus.com", "AI / R&D", "LLM & GenAI Engineer", 3.8, "Available", 4.80,
         "RAG pipelines, vector databases, LangChain, Large Language Models, and semantic search systems."),
        ("EMP019", "Tun Tun Win", "tun.tw@nexus.com", "Hardware & Embedded", "Senior FPGA Engineer", 7.5, "Busy", 4.90,
         "Verilog, VHDL, digital signal processing, and high-frequency circuit design on Xilinx/Altera boards."),
        ("EMP020", "Zin Mar Lwin", "zin.ml@nexus.com", "Project Management", "Technical Project Manager", 8.0, "Available", 4.85,
         "Agile/Scrum master, client communication, milestone tracking, and cross-functional team coordination."),
        ("EMP021", "Myo Min Aung", "myo.ma@nexus.com", "Software Engineering", "Cloud Architect", 6.5, "Available", 4.80,
         "AWS, Kubernetes, Terraform, and distributed cloud computing architecture."),
        ("EMP022", "Khin Thiri San", "khin.ts@nexus.com", "AI / R&D", "Computer Vision Specialist", 4.2, "Available", 4.75,
         "OpenCV, YOLO, object tracking, and edge AI deployment for real-time video surveillance.")
    ]

    emp_id_map = {}
    for code, name, email, dept, title, exp, avail, perf, bio in employees_data:
        existing = execute_query("SELECT id FROM employees WHERE emp_code = %s", (code,), fetchone=True)
        if not existing:
            e_id = execute_query(
                """INSERT INTO employees 
                   (emp_code, name, email, department, job_title, years_experience, current_availability_status, performance_score, bio)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (code, name, email, dept, title, exp, avail, perf, bio), commit=True, return_last_id=True
            )
            emp_id_map[code] = e_id
        else:
            emp_id_map[code] = existing["id"]

    # Skill assignments for employees (emp_code -> [(skill_name, proficiency, years)])
    skills_lookup = {r["skill_name"]: r["id"] for r in execute_query("SELECT id, skill_name FROM skills", fetchall=True)}
    
    emp_skills_mapping = {
        "EMP001": [("Python", "Expert", 6.0), ("PyTorch", "Expert", 5.0), ("Deep Learning", "Expert", 5.5),
                   ("Computer Vision", "Expert", 4.5), ("Machine Learning", "Expert", 6.0), ("Docker", "Intermediate", 3.0)],
        "EMP002": [("Python", "Expert", 7.0), ("JavaScript", "Expert", 6.0), ("React", "Expert", 5.0),
                   ("Docker", "Expert", 4.5), ("Kubernetes", "Intermediate", 3.5), ("SQL / MySQL", "Expert", 6.0),
                   ("Technical Leadership", "Expert", 4.0)],
        "EMP003": [("Embedded C/C++", "Expert", 8.0), ("ARM Architecture", "Expert", 7.0), ("PCB Design", "Expert", 6.0),
                   ("Microcontrollers (STM32/ESP32)", "Expert", 7.5), ("Oscilloscope & Debugging", "Expert", 8.0)],
        "EMP004": [("IoT Protocols (MQTT/CoAP)", "Expert", 5.5), ("Raspberry Pi", "Expert", 5.0),
                   ("Microcontrollers (STM32/ESP32)", "Expert", 5.0), ("Sensor Interfacing", "Expert", 5.0),
                   ("Python", "Intermediate", 4.0), ("Edge Computing", "Intermediate", 3.0)],
        "EMP005": [("Python", "Expert", 3.5), ("Scikit-Learn", "Expert", 3.5), ("Machine Learning", "Expert", 3.5),
                   ("Pandas / NumPy", "Expert", 3.5), ("Data Mining", "Intermediate", 2.5)],
        "EMP006": [("Python", "Expert", 4.0), ("FastAPI", "Expert", 3.5), ("PostgreSQL", "Expert", 4.0),
                   ("REST APIs", "Expert", 4.0), ("Docker", "Intermediate", 2.5)],
        "EMP007": [("Embedded C/C++", "Intermediate", 3.0), ("Microcontrollers (STM32/ESP32)", "Intermediate", 3.0),
                   ("PCB Design", "Intermediate", 2.5), ("BLE / Zigbee", "Intermediate", 2.0)],
        "EMP008": [("React", "Expert", 3.2), ("JavaScript", "Expert", 3.2), ("TypeScript", "Intermediate", 2.5),
                   ("Git / CI/CD", "Intermediate", 2.5)],
        "EMP009": [("Docker", "Expert", 4.5), ("Kubernetes", "Expert", 4.0), ("AWS / Cloud", "Expert", 4.0),
                   ("Git / CI/CD", "Expert", 4.5), ("Python", "Intermediate", 2.5)],
        "EMP010": [("ROS / Robotics", "Expert", 4.0), ("Python", "Expert", 4.0), ("Sensor Interfacing", "Expert", 3.5),
                   ("Embedded C/C++", "Intermediate", 2.5)],
        "EMP011": [("Python", "Expert", 6.0), ("Django", "Expert", 5.5), ("SQL / MySQL", "Expert", 6.0),
                   ("REST APIs", "Expert", 6.0), ("PostgreSQL", "Expert", 5.0)],
        "EMP012": [("Python", "Intermediate", 3.5), ("Git / CI/CD", "Intermediate", 3.0), ("REST APIs", "Intermediate", 3.0)],
        "EMP013": [("Python", "Expert", 4.0), ("Pandas / NumPy", "Expert", 4.0), ("Machine Learning", "Expert", 3.5),
                   ("Data Mining", "Expert", 4.0), ("SQL / MySQL", "Intermediate", 3.0)],
        "EMP014": [("Circuit Analysis", "Intermediate", 2.5), ("Oscilloscope & Debugging", "Intermediate", 2.5),
                   ("Embedded C/C++", "Beginner", 1.5)],
        "EMP015": [("JavaScript", "Intermediate", 1.5), ("React", "Intermediate", 1.5), ("REST APIs", "Intermediate", 1.5)],
        "EMP016": [("Microcontrollers (STM32/ESP32)", "Intermediate", 2.0), ("IoT Protocols (MQTT/CoAP)", "Intermediate", 2.0),
                   ("Raspberry Pi", "Intermediate", 2.0)],
        "EMP017": [("Node.js", "Expert", 4.5), ("React", "Expert", 4.0), ("TypeScript", "Intermediate", 3.0),
                   ("SQL / MySQL", "Intermediate", 3.5)],
        "EMP018": [("Python", "Expert", 3.8), ("Large Language Models", "Expert", 2.5), ("Natural Language Processing", "Expert", 3.5),
                   ("PyTorch", "Intermediate", 3.0), ("FastAPI", "Intermediate", 2.5)],
        "EMP019": [("FPGA / Verilog", "Expert", 7.5), ("PCB Design", "Expert", 7.0), ("Circuit Analysis", "Expert", 7.5)],
        "EMP020": [("Project Management", "Expert", 8.0), ("Agile / Scrum", "Expert", 8.0),
                   ("Client Communication", "Expert", 8.0), ("Technical Leadership", "Expert", 6.0)],
        "EMP021": [("AWS / Cloud", "Expert", 6.5), ("Kubernetes", "Expert", 5.5), ("Docker", "Expert", 6.0)],
        "EMP022": [("Computer Vision", "Expert", 4.2), ("PyTorch", "Expert", 4.0), ("Python", "Expert", 4.2),
                   ("Edge Computing", "Intermediate", 2.5)]
    }

    for emp_code, s_list in emp_skills_mapping.items():
        emp_id = emp_id_map.get(emp_code)
        if emp_id:
            for s_name, prof, yrs in s_list:
                s_id = skills_lookup.get(s_name)
                if s_id:
                    try:
                        execute_query(
                            """INSERT INTO employee_skills (employee_id, skill_id, proficiency_level, years_practiced)
                               VALUES (%s, %s, %s, %s)""",
                            (emp_id, s_id, prof, yrs), commit=True
                        )
                    except Exception:
                        pass
    print("[Seed] Populated employee skills relations.")

    # 5. Clients
    clients_data = [
        ("Finova International Banking", "Financial Technology", "tech@finovabank.com"),
        ("AeroSense Robotics Labs", "Aerospace & Drone Automation", "contact@aerosense.org"),
        ("MedIntel Diagnostics", "Healthcare & Medical AI", "partnerships@medintel.ai"),
        ("GreenGrid Smart Energy", "Renewable Energy & IoT", "projects@greengrid.com"),
        ("RetailPulse E-Commerce", "Retail & Consumer Goods", "dev@retailpulse.io")
    ]
    client_ids = []
    for c_name, ind, email in clients_data:
        existing = execute_query("SELECT id FROM clients WHERE client_name = %s", (c_name,), fetchone=True)
        if not existing:
            c_id = execute_query("INSERT INTO clients (client_name, industry, contact_email) VALUES (%s, %s, %s)",
                                 (c_name, ind, email), commit=True, return_last_id=True)
            client_ids.append(c_id)
        else:
            client_ids.append(existing["id"])

    # 6. Projects & Project Required Skills
    projects_data = [
        (client_ids[0], "AI Automated Fraud Detection Gateway", 
         "Build a real-time banking transaction fraud detection microservice using PyTorch, machine learning, and low-latency FastAPI pipelines.",
         "AI", 45000.00, "2026-12-30", "Pending", [
             ("Python", 5, "Expert"),
             ("Machine Learning", 5, "Expert"),
             ("PyTorch", 4, "Intermediate"),
             ("FastAPI", 4, "Intermediate"),
             ("Docker", 3, "Intermediate")
         ]),
        (client_ids[1], "Autonomous Drone Fleet Navigation & Sensor Hub",
         "Develop onboard embedded telemetry, sensor interfacing, and ROS communication node for autonomous delivery drones.",
         "IoT", 60000.00, "2027-02-15", "Pending", [
             ("ROS / Robotics", 5, "Expert"),
             ("Embedded C/C++", 5, "Expert"),
             ("Sensor Interfacing", 4, "Intermediate"),
             ("Raspberry Pi", 4, "Intermediate")
         ]),
        (client_ids[2], "Medical Imaging Diagnostic Analyzer",
         "Deep learning computer vision system for screening MRI and X-Ray scans to assist radiologists with anomaly localization.",
         "AI", 80000.00, "2027-01-20", "Pending", [
             ("Computer Vision", 5, "Expert"),
             ("PyTorch", 5, "Expert"),
             ("Deep Learning", 5, "Expert"),
             ("Python", 4, "Expert")
         ]),
        (client_ids[3], "Industrial Smart Metering IoT Gateway",
         "Design low-power edge gateway transmitting electrical grid readings via MQTT and BLE using STM32/ESP32 microcontrollers.",
         "Embedded/Hardware", 35000.00, "2026-11-30", "Pending", [
             ("Microcontrollers (STM32/ESP32)", 5, "Expert"),
             ("Embedded C/C++", 5, "Expert"),
             ("IoT Protocols (MQTT/CoAP)", 4, "Intermediate"),
             ("PCB Design", 3, "Intermediate")
         ]),
        (client_ids[4], "High-Throughput Global E-Commerce Storefront",
         "Redesign customer portal with responsive React/TypeScript frontend, microservices backend, and Kubernetes scaling.",
         "Software", 50000.00, "2026-12-15", "Pending", [
             ("React", 5, "Expert"),
             ("TypeScript", 4, "Intermediate"),
             ("Node.js", 4, "Intermediate"),
             ("SQL / MySQL", 4, "Intermediate"),
             ("Kubernetes", 3, "Intermediate")
         ])
    ]

    for c_id, p_title, desc, domain, budget, deadline, status, req_skills in projects_data:
        existing = execute_query("SELECT id FROM projects WHERE project_title = %s", (p_title,), fetchone=True)
        if not existing:
            p_id = execute_query(
                """INSERT INTO projects (client_id, project_title, description, domain, budget, deadline, status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (c_id, p_title, desc, domain, budget, deadline, status), commit=True, return_last_id=True
            )
            for s_name, weight, min_p in req_skills:
                s_id = skills_lookup.get(s_name)
                if s_id:
                    execute_query(
                        """INSERT INTO project_required_skills (project_id, skill_id, weight, min_proficiency)
                           VALUES (%s, %s, %s, %s)""",
                        (p_id, s_id, weight, min_p), commit=True
                    )
    print("[Seed] Populated client projects and skill requirements.")

    # 7. Job Postings for External Recruitment
    jobs_data = [
        ("AI & Machine Learning Engineer", "AI / R&D", 
         "Python, PyTorch, Machine Learning, Deep Learning, Scikit-Learn, Pandas / NumPy, Natural Language Processing",
         2.0, "AI & Data Science"),
        ("Embedded Firmware & IoT Developer", "Hardware & Embedded", 
         "Embedded C/C++, Microcontrollers (STM32/ESP32), IoT Protocols (MQTT/CoAP), Sensor Interfacing, PCB Design",
         1.5, "IoT & Robotics"),
        ("Full-Stack Software Engineer", "Software Engineering", 
         "Python, React, JavaScript, TypeScript, SQL / MySQL, REST APIs, Docker, Git / CI/CD",
         2.0, "Software Engineering")
    ]

    for title, dept, req_sk, min_exp, track in jobs_data:
        existing = execute_query("SELECT id FROM job_postings WHERE title = %s", (title,), fetchone=True)
        if not existing:
            execute_query(
                """INSERT INTO job_postings (title, department, required_skills, min_experience, target_discipline)
                   VALUES (%s, %s, %s, %s, %s)""",
                (title, dept, req_sk, min_exp, track), commit=True
            )
    print("[Seed] Populated job openings.")
    print("=====================================================================")
    print("SEEDING COMPLETE! Admin Login: admin@nexus.hr | Password: admin123")
    print("=====================================================================")

if __name__ == "__main__":
    seed_all()
