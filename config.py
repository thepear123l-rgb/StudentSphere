import os
from dotenv import load_dotenv

load_dotenv()

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "change-this-development-key")

CAMPUSES = {
    "main": {"name": "Main Campus", "database": "student_main"},
    "city": {"name": "City Campus", "database": "student_city"},
    "north": {"name": "North Campus", "database": "student_north"},
}

def database_config(campus_key):
    campus = CAMPUSES[campus_key]
    return {
        "dbname": campus["database"],
        "user": DB_USER,
        "password": DB_PASSWORD,
        "host": DB_HOST,
        "port": DB_PORT,
        "connect_timeout": 5,
    }
