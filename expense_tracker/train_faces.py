
import os
import django
import json
import cv2
import numpy as np
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "expense_tracker.settings"
)

django.setup()

from tracker.models import FaceProfile

recognizer = cv2.face.LBPHFaceRecognizer_create()

faces = []
labels = []

label_to_user = {}

profiles = FaceProfile.objects.all()

for label, profile in enumerate(profiles):

    samples = json.loads(profile.face_encoding)

    for sample in samples:
        face = np.array(sample, dtype=np.uint8)

        faces.append(face)
        labels.append(label)

    label_to_user[label] = profile.user_id

if len(faces) == 0:
    print("No registered faces found.")
else:
    recognizer.train(faces, np.array(labels))
    recognizer.save("face_model.yml")

    with open("face_labels.json", "w") as file:
        json.dump(label_to_user, file)

    print("Face training completed successfully!")
    print("Total registered users:", len(label_to_user))
