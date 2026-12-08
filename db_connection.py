import mysql.connector

def connect_db():
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="attendance_app",
            password="Attend@2026",
            database="employee_attendance"
        )

        print("MySQL Database Connected Successfully!")
        return connection

    except mysql.connector.Error as error:
        print("Database Connection Error:", error)
        return None


if __name__ == "__main__":
    db = connect_db()

    if db:
        db.close()