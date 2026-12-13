import argparse
import time
from math import dist

import cv2
import mediapipe as mp
import serial

RESOLUTION = (800, 600)
FPS_LIMIT = 18
EAR_THRESHOLD = 0.25
COMMAND_DURATION = 1.5
BAUD_RATE = 9600
WINDOW_NAME = "AI-SAVES Driver Monitor"

LEFT_EYE_INDICES = (362, 385, 387, 263, 373, 380)
RIGHT_EYE_INDICES = (33, 160, 158, 133, 153, 144)

NO_FACE = ("YUZ ALGILANAMADI", (160, 160, 160), b"0")
AWAKE = ("DURUM: UYANIK", (0, 255, 0), b"0")
CHECKING = ("GOZ KAPALI: SURE OLCULUYOR", (0, 215, 255), b"0")
DROWSY = ("UYKU UYARISI: IKI GOZ KAPALI", (0, 0, 255), b"1")
ONE_EYE = ("YORGUNLUK BELIRTISI: TEK GOZ KAPALI", (0, 165, 255), b"2")


def calculate_ear(eye_points):
    """Gözün dikey açıklığını yatay genişliğine oranlar."""
    width = dist(eye_points[0], eye_points[3])
    if width == 0:
        return None
    height = dist(eye_points[1], eye_points[5]) + dist(eye_points[2], eye_points[4])
    return height / (2 * width)


class EyeState:
    def __init__(self, threshold, closed_seconds):
        self.threshold = threshold
        self.closed_seconds = closed_seconds
        self.closed_count = None
        self.since = 0.0

    def update(self, left_ear, right_ear, now):
        if left_ear is None or right_ear is None:
            self.closed_count = None
            return NO_FACE

        closed_count = int(left_ear < self.threshold) + int(right_ear < self.threshold)
        if closed_count != self.closed_count:
            self.closed_count = closed_count
            self.since = now

        elapsed = now - self.since
        if closed_count == 2 and elapsed >= self.closed_seconds:
            return DROWSY
        if closed_count == 1 and elapsed >= self.closed_seconds * 1.5:
            return ONE_EYE
        if closed_count == 0:
            return AWAKE
        return CHECKING


def eye_aspect_ratios(results):
    if not results.multi_face_landmarks:
        return None, None

    landmarks = results.multi_face_landmarks[0].landmark
    return tuple(
        calculate_ear([(landmarks[index].x, landmarks[index].y) for index in indices])
        for indices in (LEFT_EYE_INDICES, RIGHT_EYE_INDICES)
    )


def draw_status(frame, status, left_ear, right_ear):
    message, color, _ = status
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(frame, message, (20, 42), font, 0.75, color, 2)
    if left_ear is not None and right_ear is not None:
        reading = f"Sol EAR: {left_ear:.2f}   Sag EAR: {right_ear:.2f}"
        cv2.putText(frame, reading, (20, 75), font, 0.6, (255, 255, 255), 2)


def serial_command(arduino, command):
    try:
        arduino.write(command)
    except serial.SerialException as error:
        print(f"Arduino bağlantısı kesildi: {error}. Ekran uyarıları devam edecek.")
        arduino.close()
        return None
    return arduino


def run_monitor(args):
    camera = cv2.VideoCapture(args.camera)
    arduino = None
    window_opened = False

    try:
        if not camera.isOpened():
            print(f"Kamera açılamadı (kamera numarası: {args.camera}).")
            return 1

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, RESOLUTION[0])
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, RESOLUTION[1])
        camera.set(cv2.CAP_PROP_FPS, FPS_LIMIT)

        if not args.no_arduino:
            try:
                arduino = serial.Serial(args.port, BAUD_RATE, write_timeout=0.2)
            except serial.SerialException as error:
                print(f"Arduino portu açılamadı ({args.port}): {error}. Ekran uyarıları devam edecek.")
            else:
                # USB seri bağlantısı bazı kartları yeniden başlatır.
                time.sleep(2)

        eye_state = EyeState(args.ear_threshold, args.closed_seconds)
        last_command = None
        next_frame = time.monotonic()

        with mp.solutions.face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as face_mesh:
            while True:
                time.sleep(max(0, next_frame - time.monotonic()))
                next_frame = time.monotonic() + 1 / FPS_LIMIT

                success, frame = camera.read()
                if not success:
                    print("Kameradan görüntü alınamadı.")
                    return 1

                frame = cv2.resize(cv2.flip(frame, 1), RESOLUTION)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                left_ear, right_ear = eye_aspect_ratios(face_mesh.process(rgb_frame))
                status = eye_state.update(left_ear, right_ear, time.monotonic())

                command = status[2]
                if arduino is not None and command != last_command:
                    arduino = serial_command(arduino, command)
                    last_command = command

                draw_status(frame, status, left_ear, right_ear)
                cv2.imshow(WINDOW_NAME, frame)
                window_opened = True
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27) or cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                    return 0
    except KeyboardInterrupt:
        return 0
    finally:
        if arduino is not None:
            arduino = serial_command(arduino, b"0")
            if arduino is not None:
                arduino.close()
        camera.release()
        if window_opened:
            cv2.destroyAllWindows()


def parse_args():
    parser = argparse.ArgumentParser(description="Web kamerayla göz kapanmasını izleyen AI-SAVES prototipi.")
    parser.add_argument("--camera", type=int, default=0, help="Kamera numarası (varsayılan: 0).")
    ports = parser.add_mutually_exclusive_group()
    ports.add_argument("--port", default="/dev/ttyUSB0", help="Arduino seri portu (varsayılan: /dev/ttyUSB0).")
    ports.add_argument("--no-arduino", action="store_true", help="Seri bağlantı olmadan çalıştır.")
    parser.add_argument("--ear-threshold", type=float, default=EAR_THRESHOLD, help="Göz kapanma eşiği (varsayılan: 0.25).")
    parser.add_argument("--closed-seconds", type=float, default=COMMAND_DURATION, help="İki göz için uyarı süresi (varsayılan: 1.5 sn).")
    args = parser.parse_args()
    if args.camera < 0:
        parser.error("--camera sıfır veya daha büyük olmalı.")
    if not 0 < args.ear_threshold < 1:
        parser.error("--ear-threshold 0 ile 1 arasında olmalı.")
    if not 0 < args.closed_seconds < float("inf"):
        parser.error("--closed-seconds pozitif ve sonlu olmalı.")
    return args


if __name__ == "__main__":
    raise SystemExit(run_monitor(parse_args()))
