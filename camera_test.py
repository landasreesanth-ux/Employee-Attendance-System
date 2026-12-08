import cv2

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not detected!")
    exit()

print("Camera opened successfully!")

while True:
    success, frame = camera.read()

    if not success:
        break

    cv2.imshow("Employee Attendance Camera", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()