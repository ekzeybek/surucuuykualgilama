import serial
import time
import cv2
import mediapipe as mp

# --- Yapılandırma Parametreleri ---
RESOLUTION = (800, 600)
FPS_LIMIT = 18
EAR_THRESHOLD = 0.25     # Göz kapatma eşiği
COMMAND_DURATION = 1.5   # Alarmın ötmesi için gereken süre (saniye)

# MediaPipe Ayarları
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    static_image_mode=False,
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5)

# Göz Landmark Indeksleri
LEFT_EYE_INDICES = [362, 385, 387, 263, 373, 380]
RIGHT_EYE_INDICES = [33, 160, 158, 133, 153, 144]

def calculate_ear(eye_points):
    """EAR (Eye Aspect Ratio) hesaplama [cite: 17, 18]"""
    # Dikey mesafeler
    d1 = ((eye_points[1][0]-eye_points[5][0])**2 + (eye_points[1][1]-eye_points[5][1])**2)**0.5
    d2 = ((eye_points[2][0]-eye_points[4][0])**2 + (eye_points[2][1]-eye_points[4][1])**2)**0.5
    # Yatay mesafe
    d3 = ((eye_points[0][0]-eye_points[3][0])**2 + (eye_points[0][1]-eye_points[3][1])**2)**0.5
    return (d1 + d2) / (2.0 * d3)

# Video Başlat
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, RESOLUTION[0])
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, RESOLUTION[1])
cap.set(cv2.CAP_PROP_FPS, FPS_LIMIT)

# Zaman Değişkenleri
both_closed_start = None
single_closed_start = None
last_frame_time = 0

try:
    arduino = serial.Serial('/dev/ttyUSB0', 9600) # USB portuna göre ttyACM0 da olabilir
except:
    arduino = None
    print("Arduino takılı değil!")

while cap.isOpened():
    current_time = time.time()
    if (current_time - last_frame_time) < (1.0/FPS_LIMIT):
        continue
    last_frame_time = current_time

    success, frame = cap.read()
    if not success: break

    frame = cv2.flip(frame, 1)
    frame = cv2.resize(frame, RESOLUTION)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb_frame)
    
    status_msg = "DURUM: UYANIK"
    msg_color = (0, 255, 0) # Yeşil

    if results.multi_face_landmarks:
        landmarks = results.multi_face_landmarks[0].landmark

        # Göz noktalarını çek
        left_eye = [(landmarks[i].x, landmarks[i].y) for i in RIGHT_EYE_INDICES]
        right_eye = [(landmarks[i].x, landmarks[i].y) for i in LEFT_EYE_INDICES]
        
        ear_left = calculate_ear(left_eye)
        ear_right = calculate_ear(right_eye)

        # Göz durumları
        left_is_closed = ear_left < EAR_THRESHOLD
        right_is_closed = ear_right < EAR_THRESHOLD

        # --- YORGUNLUK ANALİZ MANTIĞI ---
        # 1. Her iki göz kapalıysa (TAM UYKU)
        if left_is_closed and right_is_closed:
            if both_closed_start is None:
                both_closed_start = current_time
            elif current_time - both_closed_start >= COMMAND_DURATION:
                status_msg = "TEHLIKE: UYKU TESPIT EDILDI!"
                msg_color = (0, 0, 255) # Kırmızı
                if arduino: arduino.write(b'1') # Alarm sinyali
        else:
            both_closed_start = None

        # 2. Sadece biri kapalıysa veya genel yorgunluk (UZUN SÜRELİ TEK GÖZ)
        if (left_is_closed or right_is_closed) and not (left_is_closed and right_is_closed):
            if single_closed_start is None:
                single_closed_start = current_time
            elif current_time - single_closed_start >= (COMMAND_DURATION * 1.5):
                status_msg = "YORGUNLUK BELIRTISI!"
                msg_color = (0, 165, 255) # Turuncu
                if arduino: arduino.write(b'2') # Uyarı sinyali
        else:
            single_closed_start = None

        # Gözler açıldığında Arduino'yu sustur (opsiyonel)
        if not left_is_closed and not right_is_closed:
            if arduino: arduino.write(b'0')

        # Bilgi Ekranı (Üst Kısım)
        cv2.putText(frame, f"L: {ear_left:.2f}", (RESOLUTION[0]-150, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
        cv2.putText(frame, f"R: {ear_right:.2f}", (RESOLUTION[0]-150, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)

        # Ana Uyarı Mesajı (Sol Üst)
        cv2.putText(frame, status_msg, (20, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.9, msg_color, 3)

    cv2.imshow('AI-VET Driver Monitor', frame)                                                                                                                                       
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()