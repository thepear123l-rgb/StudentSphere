
import os
import subprocess
from datetime import datetime
from pathlib import Path
from config import CAMPUSES, DB_USER, DB_HOST, DB_PORT

PG_DUMP = r"C:\Program Files\PostgreSQL\19\bin\pg_dump.exe"
BACKUP_DIR = Path("backups")
BACKUP_DIR.mkdir(exist_ok=True)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
password = os.getenv("DB_PASSWORD")

if not password:
    print("DB_PASSWORD is not set.")
    raise SystemExit(1)

for key, campus in CAMPUSES.items():
    output_file = BACKUP_DIR / f"{campus['database']}_{timestamp}.backup"

    env = os.environ.copy()
    env["PGPASSWORD"] = password

    command = [
        PG_DUMP,
        "-h", DB_HOST,
        "-p", str(DB_PORT),
        "-U", DB_USER,
        "-F", "c",
        "-f", str(output_file),
        campus["database"]
    ]

    try:
        subprocess.run(command, env=env, check=True)
        print(f"{campus['name']}: Backup successful - {output_file}")

    except subprocess.CalledProcessError as error:
        print(f"{campus['name']}: Backup failed - {error}")

print("Backup process finished.")
