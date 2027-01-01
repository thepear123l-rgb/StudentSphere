# Distributed Student Information and Record Management System

A Flask + PostgreSQL educational project demonstrating campus-level horizontal fragmentation, distributed queries, application-level replication of a shared course catalog, local transactions, authentication, database connection monitoring, automated course synchronization, and scheduled database backups.

## Requirements

- Windows 10 or later
- Python 3.12
- PostgreSQL 15 or later with pgAdmin 4
- Visual Studio Code (recommended)

## Installation

1. Install Python and select **Add Python to PATH**.
2. Install PostgreSQL. Remember the password for the `postgres` account. Keep port `5432`.
3. Extract this folder to a convenient location.
4. Open the project folder in VS Code.
5. Copy `.env.example` to `.env` and set `DB_PASSWORD` and a long random `FLASK_SECRET_KEY`.
6. Open Command Prompt in the project folder and run:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
python app.py
```

7. Open http://127.0.0.1:5000.
8. Sign in using the application admin username/password configured during database initialization.

`init_db.py` creates three separate databases: `student_main`, `student_city`, and `student_north`. It creates the same schema and an initial admin account in each database.

## Features

- Student records are horizontally fragmented by campus. Each student is stored in the selected campus database.
- Student lists and dashboard information aggregate data from reachable campus databases using application-level distributed queries.
- Course catalog records are replicated across all three campus databases by the application.
- Results and attendance records are stored in the selected campus database.
- SQL operations use PostgreSQL transactions through database connection contexts.
- Passwords are stored as Werkzeug password hashes.
- The database status page checks the availability of each campus database.
- A course synchronization script (`sync_courses.py`) reconciles course records using their latest update timestamps and synchronizes them across the campus databases.
- A database backup script (`backup_databases.py`) creates separate backups of all three campus databases in the `backups` folder.

## Automated Tasks

Windows Task Scheduler is configured with two daily tasks:

| Task | Schedule | Purpose |
|---|---|---|
| StudentSphere Daily Course Sync | 9:00 PM | Runs the course synchronization script. |
| StudentSphere Daily Backup | 10:00 PM | Creates backups of the three campus databases. |

The batch files used by these tasks are:

- `sync_courses.bat`
- `create_backup.bat`

**Important:** These scheduled tasks are configured on the development computer. They are not automatically installed when another person extracts the project. The computer must be powered on and the user session must be available for the tasks to run. The tasks can be managed through Windows Task Scheduler.

## Backup and Recovery

The `backup_databases.py` script uses PostgreSQL `pg_dump` to create separate custom-format backup files for:

- `student_main`
- `student_city`
- `student_north`

Backup files are stored in the project's `backups` folder with timestamps in their filenames.

The backup and restore process was tested by restoring the campus backup files into separate test databases and checking the restored student and course records.

To restore a backup into an existing empty database, use:

```bat
pg_restore -U postgres -h localhost -p 5432 -d student_main backups\student_main_YYYYMMDD_HHMMSS.backup
```

Replace the filename with the actual backup file name. The target database must already exist and should be empty.

## Important Academic Scope Notes

- This project uses one PostgreSQL server hosting three logically separate campus databases. It demonstrates logical campus-level fragmentation, not physical distribution across separate computers.
- For a physical distribution demonstration, deploy each campus database on a separate computer or virtual machine and configure its host separately in `config.py`.
- Course replication and scheduled synchronization are sequential application-level processes. They do not implement an atomic distributed two-phase commit (2PC).
- If a campus database is unavailable during synchronization, the script cancels synchronization before writing. A failure during the write phase can still leave some campuses updated and others unchanged.
- Scheduled tasks are configured locally through Windows Task Scheduler and are not portable project configuration.
- This is an academic prototype. Before real-world deployment, add CSRF protection, stronger role-based authorization, audit logs, HTTPS, stronger input validation, and more comprehensive backup/restore procedures.