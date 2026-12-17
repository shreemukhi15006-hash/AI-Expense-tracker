
import cv2
import os

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

camera = cv2.VideoCapture(0)

os.makedirs("face_samples", exist_ok=True)

count = 0

print("Look at the camera. Press Q to stop.")

while True:
    ret, frame = camera.read()

    if not ret:
        print("Camera error!")
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(
        gray, 1.1, 5, minSize=(100, 100)
    )

    for (x, y, w, h) in faces:
        face = gray[y:y+h, x:x+w]

        cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

        if count < 30:
            count += 1
            cv2.imwrite(
                f"face_samples/sample_{count}.jpg",
                face
            )

        cv2.putText(
            frame,
            f"Samples: {count}/30",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

    cv2.imshow("Face Registration", frame)

    if count >= 30 or cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()

print(f"Captured {count} face samples.")
