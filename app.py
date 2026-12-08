from datetime import datetime
from numpy import record
from numpy import record
from openpyxl import Workbook
from flask import send_file
from io import BytesIO
from flask import Flask, render_template, request 
import mysql.connector
import os

app = Flask(__name__)

# MySQL database connection
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("DB_PASSWORD"),
        database="employee_attendance"
    )


# Home page - Employee Attendance Dashboard
@app.route("/")
def home():

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Get attendance records
    query = """
        SELECT
            a.employee_id,
            e.employee_name,
            e.department,
            a.attendance_date,
            a.check_in,
            a.check_out,
            a.working_hours,
            a.status
        FROM attendance a
        JOIN employees e
        ON a.employee_id = e.employee_id
        ORDER BY a.attendance_date DESC
    """

    cursor.execute(query)
    records = cursor.fetchall()

    # Total employees
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM employees
    """)

    total_employees = cursor.fetchone()["total"]

    # Present employees today
    cursor.execute("""
        SELECT COUNT(DISTINCT employee_id) AS present
        FROM attendance
        WHERE attendance_date = CURDATE()
        AND status = 'Present'
    """)

    present_today = cursor.fetchone()["present"]

    # Absent employees
    absent_today = total_employees - present_today

    # Attendance percentage
    if total_employees > 0:
        attendance_percentage = round(
            (present_today / total_employees) * 100, 2
        )
    else:
        attendance_percentage = 0

    # Close database connection
    cursor.close()
    conn.close()

    # Send data to HTML
    return render_template(
        "index.html",
        records=records,
        total_employees=total_employees,
        present_today=present_today,
        absent_today=absent_today,
        attendance_percentage=attendance_percentage
    )

@app.route("/start-attendance")
@app.route("/start_attendance")
def start_attendance():

    import subprocess
    import sys

    script_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "webcam_attendance.py"
    )

    try:
        subprocess.Popen(
            [sys.executable, script_path],
            cwd=os.path.dirname(os.path.abspath(__file__))
        )

        return """
        <h2>Automatic Attendance Started!</h2>
        <p>Check your webcam window.</p>
        <a href="/">Back to Dashboard</a>
        """

    except Exception as e:
        return "Error starting attendance: " + str(e)

@app.route("/register", methods=["GET", "POST"])
def register():

    message = ""

    if request.method == "POST":

        employee_id = request.form["employee_id"].strip()
        employee_name = request.form["employee_name"].strip()
        department = request.form["department"].strip()
        email = request.form["email"].strip()

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            query = """
                INSERT INTO employees
                (employee_id, employee_name, department, email)
                VALUES (%s, %s, %s, %s)
            """

            cursor.execute(query, (
                employee_id,
                employee_name,
                department,
                email
            ))

            conn.commit()

            message = "Employee registered successfully!"

        except mysql.connector.IntegrityError:
            conn.rollback()
            message = "Employee ID already exists!"
            return render_template(
                "register.html", message=message
            )

        except mysql.connector.Error as e:
            conn.rollback()
            message = "Database error: " + str(e)
            return render_template(
                "register.html", message=message
            )

        finally:
            cursor.close()
            conn.close()

        # Start webcam face registration
        import subprocess
        import sys

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    os.path.join(
                        os.path.dirname(os.path.abspath(__file__)),
                        "employee_registration.py"
                    ),
                    employee_id
                ],
                check=False
            )

            if result.returncode == 0:
                message = (
                    "Employee registered and face capture completed!"
                )
            else:
                message = (
                    "Employee saved, but face capture was not completed. "
                    "Please check the webcam."
                )

        except Exception as e:
            message = "Employee saved, but webcam error: " + str(e)

    return render_template("register.html", message=message)

@app.route("/attendance-history")
def attendance_history():

    search = request.args.get("search", "").strip()
    selected_date = request.args.get("date", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT
            a.employee_id,
            e.employee_name,
            e.department,
            a.attendance_date,
            a.check_in,
            a.check_out,
            a.working_hours,
            a.status
        FROM attendance a
        JOIN employees e
        ON a.employee_id = e.employee_id
        WHERE 1=1
    """

    params = []

    if search:
        query += """
            AND (
                a.employee_id LIKE %s
                OR e.employee_name LIKE %s
            )
        """
        params.extend([f"%{search}%", f"%{search}%"])

    if selected_date:
        query += " AND a.attendance_date = %s"
        params.append(selected_date)

    query += " ORDER BY a.attendance_date DESC, a.check_in DESC"

    cursor.execute(query, params)
    records = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "attendance_history.html",
        records=records,
        search=search,
        selected_date=selected_date
    )
@app.route("/export-attendance")
def export_attendance():

    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT
            a.employee_id,
            e.employee_name,
            e.department,
            a.attendance_date,
            a.check_in,
            a.check_out,
            a.working_hours,
            a.status
        FROM attendance a
        JOIN employees e
        ON a.employee_id = e.employee_id
        ORDER BY a.attendance_date DESC
    """

    cursor.execute(query)
    records = cursor.fetchall()

    cursor.close()
    conn.close()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Attendance Records"

    headers = [
        "Employee ID",
        "Employee Name",
        "Department",
        "Date",
        "Check-In",
        "Check-Out",
        "Working Hours",
        "Status"
    ]

    sheet.append(headers)

    for record in records:
        sheet.append(list(record))

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="Employee_Attendance.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
@app.route("/employees")
def employee_management():

    search = request.args.get("search", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
        SELECT employee_id, employee_name, department, email
        FROM employees
        WHERE employee_id LIKE %s
           OR employee_name LIKE %s
           OR department LIKE %s
        ORDER BY employee_id
    """

    search_value = f"%{search}%"

    cursor.execute(
        query,
        (search_value, search_value, search_value)
    )

    employees = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "employees.html",
        employees=employees,
        search=search
    )
@app.route("/edit-employee/<employee_id>", methods=["GET", "POST"])
def edit_employee(employee_id):

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        employee_name = request.form["employee_name"].strip()
        department = request.form["department"].strip()
        email = request.form["email"].strip()

        cursor.execute("""
            UPDATE employees
            SET employee_name = %s,
                department = %s,
                email = %s
            WHERE employee_id = %s
        """, (
            employee_name,
            department,
            email,
            employee_id
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return """
        <h2>Employee Updated Successfully!</h2>
        <a href="/employees">Back to Employee Management</a>
        """

    cursor.execute("""
        SELECT employee_id, employee_name, department, email
        FROM employees
        WHERE employee_id = %s
    """, (employee_id,))

    employee = cursor.fetchone()

    cursor.close()
    conn.close()

    if employee is None:
        return "Employee not found", 404

    return render_template(
        "edit_employee.html",
        employee=employee
    )
@app.route("/delete-employee/<employee_id>", methods=["POST"])
def delete_employee(employee_id):

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE employee_id = %s",
            (employee_id,)
        )

        attendance_count = cursor.fetchone()[0]

        if attendance_count > 0:
            return """
            <h2>Cannot Delete Employee</h2>
            <p>This employee has attendance history.</p>
            <a href="/employees">Back to Employees</a>
            """

        cursor.execute(
            "DELETE FROM employees WHERE employee_id = %s",
            (employee_id,)
        )

        conn.commit()

        return """
        <h2>Employee Deleted Successfully!</h2>
        <a href="/employees">Back to Employees</a>
        """

    except mysql.connector.Error as e:
        conn.rollback()
        return "Database error: " + str(e)

    finally:
        cursor.close()
        conn.close()
        

@app.route("/monthly-report")
def monthly_report():

    selected_month = request.args.get(
        "month",
        datetime.now().strftime("%Y-%m")
    )

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    query = """
    SELECT
        e.employee_id,
        e.employee_name,
        e.department,

        COUNT(a.attendance_id) AS present_days,

        COALESCE(
            SUM(a.working_hours), 0
        ) AS total_hours,

        (
            SELECT COUNT(*)
            FROM (
                SELECT DATE_ADD(
                    DATE_FORMAT(%s, '%%Y-%%m-01'),
                    INTERVAL seq DAY
                ) AS work_date
                FROM (
                    SELECT 0 AS seq UNION ALL SELECT 1
                    UNION ALL SELECT 2 UNION ALL SELECT 3
                    UNION ALL SELECT 4 UNION ALL SELECT 5
                    UNION ALL SELECT 6 UNION ALL SELECT 7
                    UNION ALL SELECT 8 UNION ALL SELECT 9
                    UNION ALL SELECT 10 UNION ALL SELECT 11
                    UNION ALL SELECT 12 UNION ALL SELECT 13
                    UNION ALL SELECT 14 UNION ALL SELECT 15
                    UNION ALL SELECT 16 UNION ALL SELECT 17
                    UNION ALL SELECT 18 UNION ALL SELECT 19
                    UNION ALL SELECT 20 UNION ALL SELECT 21
                    UNION ALL SELECT 22 UNION ALL SELECT 23
                    UNION ALL SELECT 24 UNION ALL SELECT 25
                    UNION ALL SELECT 26 UNION ALL SELECT 27
                    UNION ALL SELECT 28 UNION ALL SELECT 29
                    UNION ALL SELECT 30
                ) days
            ) dates
            WHERE MONTH(work_date) = MONTH(%s)
              AND YEAR(work_date) = YEAR(%s)
              AND DAYOFWEEK(work_date) != 1
        ) AS working_days

    FROM employees e

    LEFT JOIN attendance a
        ON e.employee_id = a.employee_id
        AND DATE_FORMAT(a.attendance_date, '%%Y-%%m') = %s

    GROUP BY
        e.employee_id,
        e.employee_name,
        e.department

    ORDER BY e.employee_id
"""

    cursor.execute(
        query,
        (
            selected_month + "-01",
            selected_month + "-01",
            selected_month + "-01",
            selected_month
        )
    )

    records = cursor.fetchall()

    for record in records:
        record["absent_days"] = max(
            0,
            record["working_days"] - record["present_days"]
        )

        record["attendance_percentage"] = (
            round(
                (record["present_days"] / record["working_days"]) * 100,
                2
            )
            if record["working_days"] > 0 else 0
        )

    cursor.close()
    conn.close()

    return render_template(
        "monthly_report.html",
        records=records,
        selected_month=selected_month
    )
   

if __name__ == "__main__":
    app.run(debug=True)