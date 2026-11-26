import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "nexus-hr-ai-secret-key-2026-production")
    
    # Database Configuration
    # Options: 'mysql', 'sqlite', or 'auto' (tries MySQL, falls back to SQLite)
    DB_TYPE = os.getenv("DB_TYPE", "auto")
    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "hr_recruitment_db")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
    
    SQLITE_PATH = os.getenv("SQLITE_PATH", str(BASE_DIR / "hr_recruitment.db"))
    
    # Uploads
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload
    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
