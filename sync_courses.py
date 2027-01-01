
import psycopg
from psycopg.rows import dict_row
from config import CAMPUSES, database_config

courses = {}
read_errors = []

for key, campus in CAMPUSES.items():
    try:
        with psycopg.connect(**database_config(key), row_factory=dict_row) as conn:
            records = conn.execute(
                "SELECT course_code, course_name, credit_hours, updated_at FROM courses"
            ).fetchall()

        for record in records:
            code = record["course_code"]
            current = courses.get(code)

            if current is None or record["updated_at"] > current["updated_at"]:
                courses[code] = record

        print(f"{campus['name']}: {len(records)} courses read")

    except Exception as error:
        read_errors.append(f"{campus['name']}: {error}")

if read_errors:
    print("\nSynchronization cancelled because some databases could not be read:")
    for error in read_errors:
        print(error)
    raise SystemExit(1)

if not courses:
    print("No courses available to synchronize.")
    raise SystemExit(0)

print(f"\nLatest versions found: {len(courses)}")

for key, campus in CAMPUSES.items():
    try:
        with psycopg.connect(**database_config(key)) as conn:
            for course in courses.values():
                conn.execute(
                    """
                    INSERT INTO courses
                    (course_code, course_name, credit_hours, updated_at)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (course_code)
                    DO UPDATE SET
                        course_name = EXCLUDED.course_name,
                        credit_hours = EXCLUDED.credit_hours,
                        updated_at = EXCLUDED.updated_at
                    WHERE courses.updated_at <= EXCLUDED.updated_at
                    """,
                    (
                        course["course_code"],
                        course["course_name"],
                        course["credit_hours"],
                        course["updated_at"]
                    )
                )

        print(f"{campus['name']}: Synchronization successful")

    except Exception as error:
        print(f"{campus['name']}: Synchronization failed: {error}")

print("\nCourse synchronization process finished.")
