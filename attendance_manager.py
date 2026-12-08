from db_connection import connect_db

def check_in(employee_id):
    db = connect_db()

    if db is None:
        return

    cursor = db.cursor()

    try:
        cursor.execute(
            """
            SELECT check_in
            FROM attendance
            WHERE employee_id = %s
            AND attendance_date = CURDATE()
            """,
            (employee_id,)
        )

        record = cursor.fetchone()

        if record:
            print("Employee has already checked in today.")
        else:
            cursor.execute(
                """
                INSERT INTO attendance
                (employee_id, attendance_date, check_in, status)
                VALUES (%s, CURDATE(), CURTIME(), 'Present')
                """,
                (employee_id,)
            )

            db.commit()
            print("Check-In Successful:", employee_id)

    except Exception as error:
        db.rollback()
        print("Check-In Error:", error)

    finally:
        cursor.close()
        db.close()


def check_out(employee_id):
    db = connect_db()

    if db is None:
        return

    cursor = db.cursor()

    try:
        cursor.execute(
            """
            SELECT check_in, check_out
            FROM attendance
            WHERE employee_id = %s
            AND attendance_date = CURDATE()
            """,
            (employee_id,)
        )

        record = cursor.fetchone()

        if record is None:
            print("Employee has not checked in today.")

        elif record[1] is not None:
            print("Employee has already checked out.")

        else:
            cursor.execute(
                """
                UPDATE attendance
                SET check_out = CURTIME(),
                    working_hours =
                    TIMESTAMPDIFF(MINUTE, check_in, CURTIME()) / 60.0
                WHERE employee_id = %s
                AND attendance_date = CURDATE()
                """,
                (employee_id,)
            )

            db.commit()
            print("Check-Out Successful:", employee_id)

    except Exception as error:
        db.rollback()
        print("Check-Out Error:", error)

    finally:
        cursor.close()
        db.close()


if __name__ == "__main__":
    print("1. Employee Check-In")
    print("2. Employee Check-Out")

    choice = input("Enter your choice: ")
    employee_id = input("Enter Employee ID: ")

    if choice == "1":
        check_in(employee_id)

    elif choice == "2":
        check_out(employee_id)

    else:
        print("Invalid choice")