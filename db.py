import os
import sqlite3
import pymysql
import pymysql.cursors
from config import Config

_ACTIVE_DB_TYPE = None

_DETERMINED_ENGINE = None

def get_connection():
    """
    Returns an active database connection and the active database type ('mysql' or 'sqlite').
    Caches the engine type so connection checks are only performed once.
    """
    global _DETERMINED_ENGINE
    
    # If already decided SQLite, connect directly
    if _DETERMINED_ENGINE == "sqlite":
        conn = sqlite3.connect(Config.SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn, "sqlite"

    # If already decided MySQL, connect to MySQL
    if _DETERMINED_ENGINE == "mysql":
        conn = pymysql.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            port=Config.MYSQL_PORT,
            charset="utf8mb4",
            connect_timeout=2,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False
        )
        return conn, "mysql"

    # First-time detection:
    if Config.DB_TYPE in ("mysql", "auto"):
        try:
            conn = pymysql.connect(
                host=Config.MYSQL_HOST,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                database=Config.MYSQL_DB,
                port=Config.MYSQL_PORT,
                charset="utf8mb4",
                connect_timeout=2,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False
            )
            _DETERMINED_ENGINE = "mysql"
            print("[DB] Connected to MySQL successfully.")
            return conn, "mysql"
        except Exception as e:
            if Config.DB_TYPE == "mysql":
                raise RuntimeError(
                    f"MySQL connection failed to {Config.MYSQL_HOST}:{Config.MYSQL_PORT}/{Config.MYSQL_DB}. "
                    f"Error: {e}"
                )
            print(f"[DB] MySQL unavailable ({e}). Falling back to local SQLite: {Config.SQLITE_PATH}")

    # Fallback to SQLite
    os.makedirs(os.path.dirname(os.path.abspath(Config.SQLITE_PATH)), exist_ok=True)
    conn = sqlite3.connect(Config.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    _DETERMINED_ENGINE = "sqlite"
    return conn, "sqlite"


def execute_query(query, params=None, fetchone=False, fetchall=False, commit=False, return_last_id=False):
    """
    Executes a query with parameters, normalizing syntax between MySQL (%s) and SQLite (?).
    Returns results as dictionary or list of dictionaries.
    """
    conn, db_type = get_connection()
    cursor = None
    try:
        # Convert %s placeholders to ? if using SQLite
        exec_query = query
        if db_type == "sqlite":
            exec_query = query.replace("%s", "?")

        cursor = conn.cursor()
        cursor.execute(exec_query, params or ())
        
        last_id = None
        if commit:
            conn.commit()
            if return_last_id:
                if db_type == "mysql":
                    last_id = cursor.lastrowid
                else:
                    last_id = cursor.lastrowid

        if fetchone:
            row = cursor.fetchone()
            if row is not None and db_type == "sqlite":
                return dict(row)
            return row
            
        if fetchall:
            rows = cursor.fetchall()
            if db_type == "sqlite":
                return [dict(r) for r in rows]
            return rows
            
        if return_last_id:
            return last_id
            
        return cursor.rowcount
    finally:
        if cursor:
            cursor.close()
        conn.close()


def get_active_db_type():
    global _ACTIVE_DB_TYPE
    if not _ACTIVE_DB_TYPE:
        _, db_type = get_connection()
        return db_type
    return _ACTIVE_DB_TYPE


def init_db():
    """
    Initializes the database schema if not present.
    """
    conn, db_type = get_connection()
    try:
        if db_type == "mysql":
            # Read schema.sql and execute
            schema_file = os.path.join(os.path.dirname(__file__), "schema.sql")
            if os.path.exists(schema_file):
                with open(schema_file, "r", encoding="utf-8") as f:
                    sql_commands = f.read()
                # Split by semicolon and run statements
                cursor = conn.cursor()
                for statement in sql_commands.split(";"):
                    stmt = statement.strip()
                    if stmt and not stmt.lower().startswith("create database") and not stmt.lower().startswith("use "):
                        try:
                            cursor.execute(stmt)
                        except Exception as ex:
                            pass
                conn.commit()
                cursor.close()
                print("[DB] MySQL schema verified and ready.")
        else:
            # SQLite schema initialization
            cursor = conn.cursor()
            cursor.executescript("""
            CREATE TABLE IF NOT EXISTS hr_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'HR Admin',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill_name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                emp_code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                department TEXT NOT NULL,
                job_title TEXT NOT NULL,
                years_experience REAL NOT NULL DEFAULT 0.0,
                current_availability_status TEXT NOT NULL DEFAULT 'Available',
                performance_score REAL NOT NULL DEFAULT 4.00,
                bio TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS employee_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                skill_id INTEGER NOT NULL,
                proficiency_level TEXT NOT NULL DEFAULT 'Intermediate',
                years_practiced REAL DEFAULT 1.0,
                UNIQUE(employee_id, skill_id),
                FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
                FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_name TEXT NOT NULL,
                industry TEXT,
                contact_email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL,
                project_title TEXT NOT NULL,
                description TEXT,
                domain TEXT NOT NULL DEFAULT 'Software',
                budget REAL DEFAULT 0.00,
                deadline DATE,
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS project_required_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                skill_id INTEGER NOT NULL,
                weight INTEGER NOT NULL DEFAULT 3,
                min_proficiency TEXT NOT NULL DEFAULT 'Intermediate',
                UNIQUE(project_id, skill_id),
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS project_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                employee_id INTEGER NOT NULL,
                match_score REAL DEFAULT 0.00,
                assigned_role TEXT DEFAULT 'Team Member',
                assigned_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(project_id, employee_id),
                FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
                FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS universities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                university_name TEXT NOT NULL UNIQUE,
                city_state TEXT,
                reputation_tier TEXT NOT NULL DEFAULT 'Tier 2',
                accreditation TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS university_programs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                university_id INTEGER NOT NULL,
                engineering_track TEXT NOT NULL,
                program_rating REAL NOT NULL DEFAULT 3.00,
                notable_labs_or_curriculum TEXT,
                UNIQUE(university_id, engineering_track),
                FOREIGN KEY (university_id) REFERENCES universities(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS job_postings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                department TEXT NOT NULL,
                required_skills TEXT NOT NULL,
                min_experience REAL DEFAULT 0.0,
                target_discipline TEXT NOT NULL DEFAULT 'Software Engineering',
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                university_id INTEGER NULL,
                degree TEXT,
                graduation_year INTEGER,
                raw_resume_text TEXT,
                resume_file_path TEXT,
                extracted_skills TEXT,
                university_score REAL DEFAULT 0.00,
                skill_match_score REAL DEFAULT 0.00,
                total_fit_score REAL DEFAULT 0.00,
                status TEXT DEFAULT 'Applied',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES job_postings(id) ON DELETE CASCADE,
                FOREIGN KEY (university_id) REFERENCES universities(id) ON DELETE SET NULL
            );
            """)
            conn.commit()
            print("[DB] SQLite schema verified and ready.")
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
