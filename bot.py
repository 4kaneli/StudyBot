import cv2
import numpy as np
import pygame
import random
import threading
import time
import mediapipe as mp

# --------------------------
# AUDIO CON PYGAME
# --------------------------
pygame.mixer.init()
audio_hi = pygame.mixer.Sound("sound/hi.mp3")
audio_stay = pygame.mixer.Sound("sound/stayhere.mp3")
audio_comingback = pygame.mixer.Sound("sound/comingback.mp3")

# --------------------------
# FUNZIONE LOOP AUDIO STAY
# --------------------------
exit_audio_running = False
exit_audio_thread = None
talking = False
mouth_state = "neutral"

def stay_loop():
    global exit_audio_running, talking, mouth_state
    while exit_audio_running:
        pygame.mixer.stop()
        talking = True       # attiva movimento occhi e bocca
        mouth_state = "sad"  # bocca triste
        audio_stay.play()
        time.sleep(audio_stay.get_length() + 2)
        talking = False      # fine movimento alla fine di ogni riproduzione

# --------------------------
# WEBCAM
# --------------------------
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Errore: impossibile aprire la webcam")
    exit()

mp_face = mp.solutions.face_detection
face_detector = mp_face.FaceDetection(model_selection=0, min_detection_confidence=0.5)

# --------------------------
# STATI
# --------------------------
face_present = False
was_present = False
first_exit_done = False
eye_closed = False
eye_timer = time.time()

# --------------------------
# FINESTRA FULLSCREEN
# --------------------------
cv2.namedWindow("Occhi e Bocca Interattiva", cv2.WND_PROP_FULLSCREEN)
cv2.setWindowProperty("Occhi e Bocca Interattiva", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

# --------------------------
# AUDIO HI ALL’AVVIO
# --------------------------
pygame.mixer.stop()
audio_hi.play()
talking = True
mouth_state = "happy"  # bocca felice all’avvio

# --------------------------
# LOOP PRINCIPALE
# --------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_detector.process(frame_rgb)
    face_present = results.detections is not None

    # --------------------------
    # LOGICA AUDIO
    # --------------------------
    if face_present and not was_present:
        # Torna nell’inquadratura
        if exit_audio_running:
            exit_audio_running = False
            if exit_audio_thread is not None:
                exit_audio_thread.join()
        if first_exit_done:
            pygame.mixer.stop()
            audio_comingback.play()
            talking = True
            mouth_state = "happy"

    elif not face_present and was_present:
        # Esci dall’inquadratura
        if first_exit_done:
            if not exit_audio_running:
                exit_audio_running = True
                exit_audio_thread = threading.Thread(target=stay_loop, daemon=True)
                exit_audio_thread.start()
        else:
            first_exit_done = True
            exit_audio_running = True
            exit_audio_thread = threading.Thread(target=stay_loop, daemon=True)
            exit_audio_thread.start()

    was_present = face_present

    # --------------------------
    # OCCHI CHE SBATTONO SOLO SE PARLA
    # --------------------------
    if talking and time.time() - eye_timer > 0.3:
        eye_closed = not eye_closed
        eye_timer = time.time()
    elif not talking:
        eye_closed = False  # occhi aperti fissi se non parla

    # --------------------------
    # DISEGNO OCCHI E BOCCA SU SCHERMO NERO
    # --------------------------
    h, w = 720, 1280
    black_frame = np.zeros((h, w, 3), dtype=np.uint8)

    eye_y = h // 2 - 50
    left_x = w // 2 - 200
    right_x = w // 2 + 200

    # Occhi
    if not eye_closed:
        cv2.ellipse(black_frame, (left_x, eye_y), (80,50), 0,0,360, (255,255,255), -1)
        cv2.ellipse(black_frame, (right_x, eye_y), (80,50), 0,0,360, (255,255,255), -1)
        cv2.circle(black_frame, (left_x, eye_y), 20, (0,0,0), -1)
        cv2.circle(black_frame, (right_x, eye_y), 20, (0,0,0), -1)
    else:
        cv2.line(black_frame, (left_x-60, eye_y), (left_x+60, eye_y), (255,255,255), 6)
        cv2.line(black_frame, (right_x-60, eye_y), (right_x+60, eye_y), (255,255,255), 6)

    # Bocca
    mouth_x = w // 2
    mouth_y = eye_y + 180
    mouth_width = 120
    if talking:
        mouth_height = random.randint(10,30)
    else:
        mouth_height = 10

    if mouth_state == "sad":
        # bocca triste
        cv2.ellipse(black_frame, (mouth_x, mouth_y+20), (mouth_width, mouth_height), 0, 180, 360, (255,255,255), 6)
    elif mouth_state == "happy":
        # bocca felice
        cv2.ellipse(black_frame, (mouth_x, mouth_y), (mouth_width, mouth_height), 0,0,180, (255,255,255), 6)
    else:
        cv2.line(black_frame, (mouth_x - mouth_width, mouth_y), (mouth_x + mouth_width, mouth_y), (255,255,255), 6)

    # Fine movimento bocca quando audio finisce
    if not pygame.mixer.get_busy():
        talking = False

    cv2.imshow("Occhi e Bocca Interattiva", black_frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

# --------------------------
# PULIZIA
# --------------------------
exit_audio_running = False
if exit_audio_thread is not None:
    exit_audio_thread.join()
cap.release()
cv2.destroyAllWindows()
pygame.mixer.stop()
