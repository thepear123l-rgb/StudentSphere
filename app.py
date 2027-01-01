from datetime import date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg
from psycopg.rows import dict_row
from werkzeug.security import check_password_hash
from config import CAMPUSES, SECRET_KEY, database_config

app = Flask(__name__)
app.secret_key = SECRET_KEY


def connect(campus_key):
    return psycopg.connect(**database_config(campus_key), row_factory=dict_row)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def grade_for(marks):
    if marks >= 90: return "A+"
    if marks >= 85: return "A"
    if marks >= 75: return "B+"
    if marks >= 70: return "B"
    if marks >= 65: return "C+"
    if marks >= 60: return "C"
    if marks >= 50: return "D"
    return "F"

@app.route("/")
def home():
    if "username" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        for key in CAMPUSES:
            try:
                with connect(key) as conn:
                    user = conn.execute("SELECT * FROM users WHERE username=%s", (username,)).fetchone()
                if user and check_password_hash(user["password_hash"], password):
                    session["username"] = username
                    session["role"] = user["role"]
                    flash("Welcome back.", "success")
                    return redirect(url_for("dashboard"))
            except psycopg.Error:
                continue
        flash("Invalid username or password, or databases are not initialized.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    totals = []
    total_students = 0
    total_courses = 0
    for key, campus in CAMPUSES.items():
        try:
            with connect(key) as conn:
                students = conn.execute("SELECT COUNT(*) AS n FROM students").fetchone()["n"]
                courses = conn.execute("SELECT COUNT(*) AS n FROM courses").fetchone()["n"]
            totals.append({"name": campus["name"], "students": students, "courses": courses})
            total_students += students
            total_courses = max(total_courses, courses)
        except psycopg.Error:
            totals.append({"name": campus["name"], "students": "Offline", "courses": "Offline"})
    return render_template("dashboard.html", totals=totals, total_students=total_students, total_courses=total_courses)

@app.route("/students", methods=["GET", "POST"])
@login_required
def students():
    selected = request.args.get("campus", "all")
    if request.method == "POST":
        key = request.form["campus"]
        try:
            with connect(key) as conn:
                conn.execute("INSERT INTO students(registration_no,full_name,email,phone,program,semester,campus_id) VALUES(%s,%s,%s,%s,%s,%s,%s)", (
                    request.form["registration_no"].strip(), request.form["full_name"].strip(), request.form["email"].strip(),
                    request.form.get("phone", "").strip(), request.form["program"].strip(), int(request.form["semester"]),
                    {"main":"MAIN","city":"CITY","north":"NORTH"}[key]))
            flash("Student added successfully.", "success")
        except (psycopg.Error, ValueError) as exc:
            flash(f"Could not add student: {exc}", "danger")
        return redirect(url_for("students"))
    records = []
    keys = CAMPUSES.keys() if selected == "all" else [selected]
    for key in keys:
        try:
            with connect(key) as conn:
                rows = conn.execute("SELECT student_id,registration_no,full_name,email,program,semester,campus_id FROM students ORDER BY student_id DESC").fetchall()
                for row in rows:
                    row["campus_key"] = key
                    row["campus_name"] = CAMPUSES[key]["name"]
                    records.append(row)
        except psycopg.Error:
            flash(f"{CAMPUSES[key]['name']} database is unavailable.", "warning")
    return render_template("students.html", records=records, campuses=CAMPUSES, selected=selected)

@app.route("/students/<campus_key>/<int:student_id>/delete", methods=["POST"])
@login_required
def delete_student(campus_key, student_id):
    if campus_key not in CAMPUSES:
        return redirect(url_for("students"))
    try:
        with connect(campus_key) as conn:
            conn.execute("DELETE FROM students WHERE student_id=%s", (student_id,))
        flash("Student deleted.", "success")
    except psycopg.Error as exc:
        flash(f"Delete failed: {exc}", "danger")
    return redirect(url_for("students"))

@app.route("/courses", methods=["GET", "POST"])
@login_required
def courses():
    if request.method == "POST":
        code = request.form["course_code"].strip().upper()
        name = request.form["course_name"].strip()
        hours = int(request.form["credit_hours"])
        completed = []
        try:
            for key in CAMPUSES:
                with connect(key) as conn:
                    conn.execute("INSERT INTO courses(course_code,course_name,credit_hours) VALUES(%s,%s,%s) ON CONFLICT(course_code) DO UPDATE SET course_name=EXCLUDED.course_name,credit_hours=EXCLUDED.credit_hours,updated_at=CURRENT_TIMESTAMP", (code,name,hours))
                completed.append(key)
            flash("Course replicated to all three campus databases.", "success")
        except (psycopg.Error, ValueError) as exc:
            flash(f"Replication was incomplete. Updated campuses: {', '.join(completed) or 'none'}. Check databases and retry. Details: {exc}", "danger")
        return redirect(url_for("courses"))
    course_map = {}
    for key, campus in CAMPUSES.items():
        try:
            with connect(key) as conn:
                rows = conn.execute("SELECT course_code,course_name,credit_hours FROM courses ORDER BY course_code").fetchall()
            course_map[key] = rows
        except psycopg.Error:
            course_map[key] = []
    return render_template("courses.html", course_map=course_map, campuses=CAMPUSES)

@app.route("/results", methods=["GET", "POST"])
@login_required
def results():
    if request.method == "POST":
        key = request.form["campus"]
        marks = float(request.form["marks"])
        try:
            with connect(key) as conn:
                conn.execute("INSERT INTO results(student_id,course_code,marks,grade) VALUES(%s,%s,%s,%s) ON CONFLICT(student_id,course_code) DO UPDATE SET marks=EXCLUDED.marks,grade=EXCLUDED.grade", (int(request.form["student_id"]),request.form["course_code"].strip().upper(),marks,grade_for(marks)))
            flash("Result saved.", "success")
        except (psycopg.Error, ValueError) as exc:
            flash(f"Could not save result: {exc}", "danger")
        return redirect(url_for("results"))
    rows = []
    for key, campus in CAMPUSES.items():
        try:
            with connect(key) as conn:
                data = conn.execute("SELECT r.result_id,s.registration_no,s.full_name,r.course_code,r.marks,r.grade FROM results r JOIN students s ON s.student_id=r.student_id ORDER BY r.result_id DESC").fetchall()
            for row in data:
                row["campus"] = campus["name"]
                rows.append(row)
        except psycopg.Error:
            pass
    return render_template("results.html", records=rows, campuses=CAMPUSES)

@app.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance():
    if request.method == "POST":
        key = request.form["campus"]
        try:
            with connect(key) as conn:
                conn.execute("INSERT INTO attendance(student_id,attendance_date,status) VALUES(%s,%s,%s) ON CONFLICT(student_id,attendance_date) DO UPDATE SET status=EXCLUDED.status", (int(request.form["student_id"]),request.form["attendance_date"],request.form["status"]))
            flash("Attendance saved.", "success")
        except (psycopg.Error, ValueError) as exc:
            flash(f"Could not save attendance: {exc}", "danger")
        return redirect(url_for("attendance"))
    rows = []
    for key, campus in CAMPUSES.items():
        try:
            with connect(key) as conn:
                data = conn.execute("SELECT a.attendance_date,a.status,s.registration_no,s.full_name FROM attendance a JOIN students s ON s.student_id=a.student_id ORDER BY a.attendance_date DESC LIMIT 100").fetchall()
            for row in data:
                row["campus"] = campus["name"]
                rows.append(row)
        except psycopg.Error:
            pass
    return render_template("attendance.html", records=rows, campuses=CAMPUSES, today=date.today().isoformat())

@app.route("/health")
@login_required
def health():
    status = []
    for key, campus in CAMPUSES.items():
        try:
            with connect(key) as conn:
                conn.execute("SELECT 1")
            status.append({"name": campus["name"], "database": campus["database"], "online": True})
        except psycopg.Error:
            status.append({"name": campus["name"], "database": campus["database"], "online": False})
    return render_template("health.html", status=status)

if __name__ == "__main__":
    app.run(debug=True)
