
import cv2

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    print("Camera not detected!")
else:
    print("Camera opened successfully!")

    while True:
        ret, frame = camera.read()

        if not ret:
            print("Cannot read camera!")
            break

        cv2.imshow("AI Expense Tracker - Face Test", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

camera.release()
cv2.destroyAllWindows()
