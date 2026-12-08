import cv2
import os
import json
import time
import mysql.connector
from datetime import datetime, timedelta

# 1. DATABASE CONFIGURATION
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": os.getenv("DB_PASSWORD"),
    "database": "employee_attendance"
}

if not DB_CONFIG["password"]:
    raise RuntimeError("Set the DB_PASSWORD environment variable first.")

# 2. PROJECT FILE PATHS
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "trainer.yml")
LABEL_PATH = os.path.join(BASE_DIR, "labels.json")
CASCADE_PATH = os.path.join(
    BASE_DIR, "haarcascade_frontalface_default.xml"
)

# 3. LOAD FACE RECOGNITION
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read(MODEL_PATH)

with open(LABEL_PATH, "r") as file:
    employee_mapping = json.load(file)

face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

if face_cascade.empty():
    raise RuntimeError("Face detection model not loaded!")

THRESHOLD = 70

# 4. DATABASE CONNECTION
db = mysql.connector.connect(**DB_CONFIG)
cursor = db.cursor()

print("MySQL Database Connected Successfully!")

# 5. EMPLOYEE DETAILS
def get_employee(employee_id):
    cursor.execute(
        """
        SELECT employee_id, employee_name, department
        FROM employees
        WHERE employee_id = %s
        """,
        (employee_id,)
    )
    return cursor.fetchone()


# 6. AUTOMATIC ATTENDANCE
def automatic_attendance(employee_id):

    today = datetime.now().date()
    now = datetime.now()

    cursor.execute(
        """
        SELECT attendance_id, check_in, check_out
        FROM attendance
        WHERE employee_id = %s
        AND attendance_date = %s
        """,
        (employee_id, today)
    )

    record = cursor.fetchone()

    # First recognition: CHECK-IN
    if record is None:
        cursor.execute(
            """
            INSERT INTO attendance
            (employee_id, attendance_date, check_in, status)
            VALUES (%s, %s, CURTIME(), 'Present')
            """,
            (employee_id, today)
        )
        db.commit()
        return "CHECK-IN SUCCESSFUL"

    attendance_id, check_in, check_out = record

    if check_out is not None:
        return "ALREADY CHECKED OUT"

    # Require a minimum 30-minute gap
    check_in_datetime = datetime.combine(today, check_in)

    if now - check_in_datetime < timedelta(minutes=30):
        return "CHECK-OUT AVAILABLE AFTER 30 MINUTES"

    # Second recognition: CHECK-OUT
    cursor.execute(
        """
        UPDATE attendance
        SET check_out = CURTIME(),
            working_hours = ROUND(
                TIMESTAMPDIFF(
                    SECOND,
                    check_in,
                    CURTIME()
                ) / 3600,
                2
            )
        WHERE attendance_id = %s
        """,
        (attendance_id,)
    )

    db.commit()
    return "CHECK-OUT SUCCESSFUL"


# 7. OPEN WEBCAM
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    cursor.close()
    db.close()
    raise RuntimeError("Camera not available!")

print("\nAUTOMATIC EMPLOYEE ATTENDANCE STARTED")
print("First visit = Check-In")
print("Return after 30 minutes = Check-Out")
print("Press Q to quit")

# Prevent repeated attendance during continuous detection
processed_this_visit = set()
last_seen = {}

ABSENCE_RESET_SECONDS = 5

# 8. FACE RECOGNITION LOOP
try:
    while True:

        success, frame = camera.read()

        if not success:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        recognized_now = set()
        messages = []

        for (x, y, w, h) in faces:

            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, (200, 200))

            label, confidence = recognizer.predict(face)
            employee_id = employee_mapping.get(str(label))

            if confidence <= THRESHOLD and employee_id:

                details = get_employee(employee_id)

                if details:
                    emp_id, name, department = details
                    recognized_now.add(emp_id)

                    color = (0, 255, 0)
                    display_text = f"{name} - {emp_id}"

                    # Process only once during each camera visit
                    if emp_id not in processed_this_visit:

                        result = automatic_attendance(emp_id)

                        processed_this_visit.add(emp_id)
                        messages.append(result)

                    last_seen[emp_id] = time.time()

                else:
                    color = (0, 0, 255)
                    display_text = "Not Registered"

            else:
                color = (0, 0, 255)
                display_text = "Unknown Employee"

            cv2.rectangle(
                frame, (x, y), (x+w, y+h), color, 2
            )

            cv2.putText(
                frame, display_text, (x, y-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, color, 2
            )

        # Re-arm only after employee is absent for 5 seconds
        current_time = time.time()

        for emp_id in list(processed_this_visit):
            if (
                emp_id not in recognized_now
                and current_time - last_seen.get(emp_id, 0)
                >= ABSENCE_RESET_SECONDS
            ):
                processed_this_visit.remove(emp_id)

        # Display attendance messages
        for index, message in enumerate(messages):
            cv2.putText(
                frame, message,
                (10, 70 + index * 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65, (0, 255, 255), 2
            )
            print(message)

        cv2.putText(
            frame,
            "AUTOMATIC ATTENDANCE | Q: QUIT",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6, (255, 255, 0), 2
        )

        cv2.imshow("Automatic Employee Attendance", frame)

        key = cv2.waitKey(1) & 0xFF

        if key in [ord('q'), ord('Q')]:
            break

finally:
    camera.release()
    cv2.destroyAllWindows()
    cursor.close()
    db.close()

    print("Attendance System Closed!")