import cv2
import os
import json
import numpy as np

# Dataset location
dataset_path = "dataset"

# Create LBPH recognizer
recognizer = cv2.face.LBPHFaceRecognizer_create()

faces = []
labels = []

# Employee ID mapping
employee_mapping = {}
current_label = 0

# Read employee folders
for employee_id in sorted(os.listdir(dataset_path)):

    employee_folder = os.path.join(
        dataset_path, employee_id
    )

    if not os.path.isdir(employee_folder):
        continue

    employee_mapping[current_label] = employee_id

    for image_name in os.listdir(employee_folder):

        image_path = os.path.join(
            employee_folder, image_name
        )

        image = cv2.imread(
            image_path, cv2.IMREAD_GRAYSCALE
        )

        if image is None:
            continue

        # Resize all images to same size
        image = cv2.resize(image, (200, 200))

        faces.append(image)
        labels.append(current_label)

    current_label += 1

# Check dataset
if len(faces) == 0:
    print("No training images found!")
    exit()

# Train model
recognizer.train(
    faces,
    np.array(labels, dtype=np.int32)
)

# Save trained model
recognizer.save("trainer.yml")

# Save employee mapping
with open("labels.json", "w") as file:
    json.dump(employee_mapping, file)

print("Training completed successfully!")
print("Total images:", len(faces))
print("Employees:", len(employee_mapping))
print("Model saved as trainer.yml")