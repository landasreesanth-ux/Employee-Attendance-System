import cv2
import os
import json

# 1. Load trained recognition model
recognizer = cv2.face.LBPHFaceRecognizer_create()
recognizer.read("trainer.yml")

# 2. Load employee labels
with open("labels.json", "r") as file:
    employee_mapping = json.load(file)

# 3. Employee details
employee_details = {
    "EMP001": {
        "name": "SreeSanth",
        "department": "CSE"
    }
}

# 4. Load face detection model
model_path = os.path.join(
    os.path.dirname(__file__),
    "haarcascade_frontalface_default.xml"
)

face_cascade = cv2.CascadeClassifier(model_path)

if face_cascade.empty():
    print("Face detection model not loaded!")
    exit()

# 5. Open webcam
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not available!")
    exit()

print("Employee recognition started!")
print("Press Q to stop.")

# Lower confidence is better
THRESHOLD = 70

# Avoid printing employee details in every frame
last_employee = None

try:
    while True:

        success, frame = camera.read()

        if not success:
            print("Camera reading failed!")
            break

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(100, 100)
        )

        for (x, y, w, h) in faces:

            face = gray[y:y+h, x:x+w]
            face = cv2.resize(face, (200, 200))

            label, confidence = recognizer.predict(face)

            if (
                confidence <= THRESHOLD
                and str(label) in employee_mapping
            ):

                employee_id = employee_mapping[str(label)]

                details = employee_details.get(employee_id)

                if details:
                    name = details["name"]
                    department = details["department"]

                    display_text = f"{employee_id} - {name}"
                    color = (0, 255, 0)

                    if last_employee != employee_id:
                        print("Employee Recognized!")
                        print("Employee ID:", employee_id)
                        print("Employee Name:", name)
                        print("Department:", department)

                        last_employee = employee_id
                else:
                    display_text = "Employee Details Not Found"
                    color = (0, 0, 255)

            else:
                display_text = "Unknown Employee"
                color = (0, 0, 255)
                last_employee = None

            # Draw rectangle
            cv2.rectangle(
                frame,
                (x, y),
                (x+w, y+h),
                color,
                2
            )

            # Display employee details
            cv2.putText(
                frame,
                display_text,
                (x, y-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2
            )

        cv2.imshow(
            "Employee Face Recognition",
            frame
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break

finally:
    camera.release()
    cv2.destroyAllWindows()
    print("Camera closed successfully!")