import getpass
from pathlib import Path
import psycopg
from werkzeug.security import generate_password_hash
from config import CAMPUSES, DB_USER, DB_HOST, DB_PORT

password = getpass.getpass("Enter PostgreSQL postgres-user password: ")
admin_password = getpass.getpass("Create password for application admin: ")
username = input("Application admin username [admin]: ").strip() or "admin"
schema = Path("database/schema.sql").read_text(encoding="utf-8")
campus_rows = {
    "main": ("MAIN", "Main Campus", "Central location"),
    "city": ("CITY", "City Campus", "City location"),
    "north": ("NORTH", "North Campus", "Northern location"),
}
for key, campus in CAMPUSES.items():
    print(f"Setting up {campus['database']}...")
    with psycopg.connect(dbname="postgres", user=DB_USER, password=password, host=DB_HOST, port=DB_PORT, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (campus["database"],)).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{campus["database"]}"')
    with psycopg.connect(dbname=campus["database"], user=DB_USER, password=password, host=DB_HOST, port=DB_PORT) as conn:
        conn.execute(schema)
        campus_id, campus_name, location = campus_rows[key]
        conn.execute("INSERT INTO campuses(campus_id,campus_name,location) VALUES(%s,%s,%s) ON CONFLICT(campus_id) DO UPDATE SET campus_name=EXCLUDED.campus_name, location=EXCLUDED.location", (campus_id,campus_name,location))
        conn.execute("INSERT INTO users(username,password_hash,role) VALUES(%s,%s,'admin') ON CONFLICT(username) DO NOTHING", (username, generate_password_hash(admin_password)))
        conn.commit()
print("All three campus databases are ready.")
print("Admin account created in each database. Keep your credentials private.")
