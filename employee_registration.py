import cv2
import os
import sys

# Get employee ID from Flask
if len(sys.argv) < 2:
    print("Employee ID not provided!")
    sys.exit()

employee_id = sys.argv[1]

# Create employee dataset folder
base_dir = os.path.dirname(os.path.abspath(__file__))
folder = os.path.join(base_dir, "dataset", employee_id)
os.makedirs(folder, exist_ok=True)

# Load Haar Cascade
model_path = os.path.join(
    base_dir,
    "haarcascade_frontalface_default.xml"
)

face_cascade = cv2.CascadeClassifier(model_path)

if face_cascade.empty():
    print("Face model not loaded!")
    sys.exit()

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not detected!")
    sys.exit()

count = 0
total_images = 30

print("Employee registration started!")
print("Employee ID:", employee_id)
print("Press SPACE to capture.")
print("Press Q to stop.")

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

    for (x, y, w, h) in faces:
        cv2.rectangle(
            frame, (x, y), (x+w, y+h),
            (0, 255, 0), 2
        )

    cv2.putText(
        frame, f"Employee: {employee_id}",
        (20, 35), cv2.FONT_HERSHEY_SIMPLEX,
        0.7, (0, 255, 0), 2
    )

    cv2.putText(
        frame, f"Images: {count}/{total_images}",
        (20, 70), cv2.FONT_HERSHEY_SIMPLEX,
        0.7, (0, 255, 0), 2
    )

    cv2.imshow("Employee Registration", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == ord(' ') and len(faces) == 1:
        x, y, w, h = faces[0]
        face = gray[y:y+h, x:x+w]

        filename = os.path.join(
            folder, f"{count + 1}.jpg"
        )

        cv2.imwrite(filename, face)
        count += 1
        print(f"Image {count} saved!")

    elif key == ord(' ') and len(faces) != 1:
        print("Show exactly one face.")

    if count >= total_images:
        print("Registration completed!")
        break

    if key == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()