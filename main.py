import cv2
import threading
import queue
import time
import pyttsx3
from ultralytics import YOLO
import pythoncom
# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
CONFIDENCE_THRESHOLD = 0.3
COOLDOWN_SECONDS = 1.2
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720

AREA_FAR_MAX = 0.02
AREA_AHEAD_MAX = 0.08

# ─────────────────────────────────────────────
# SPEECH SYSTEM (NON-BLOCKING)
# ─────────────────────────────────────────────


speech_queue = queue.Queue()

import win32com.client # Add to top

def speech_worker():
    pythoncom.CoInitialize() 
    # Bypass pyttsx3 completely and use native Windows TTS
    speaker = win32com.client.Dispatch("SAPI.SpVoice")

    while True:
        text = speech_queue.get()
        if text is None:
            break

        while not speech_queue.empty():
            try:
                new_text = speech_queue.get_nowait()
                if new_text is None:
                    return
                text = new_text
            except queue.Empty:
                break

        print(f"🔊 Native Speaking: {text}") 
        speaker.Speak(text) # Automatically blocks and plays, no runAndWait() needed!

threading.Thread(target=speech_worker, daemon=True).start()
def speak(text):
    speech_queue.put(text)

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def get_position(cx, w):
    if cx < w/3:
        return "left"
    elif cx < 2*w/3:
        return "center"
    return "right"

def estimate_distance(area, frame_area):
    ratio = area / frame_area
    if ratio < AREA_FAR_MAX:
        return "far"
    elif ratio < AREA_AHEAD_MAX:
        return "ahead"
    return "very close"

# ─────────────────────────────────────────────
# SPEAK STATE (SMART FILTER)
# ─────────────────────────────────────────────
class SpeakState:
    def __init__(self):
        self.last_label = ""
        self.last_position = ""
        self.last_distance = ""
        self.last_time = 0

    def should_speak(self, label, position, distance):
        now = time.time()

    # Always allow speaking after cooldown
        if now - self.last_time > COOLDOWN_SECONDS:
            return True

    # Otherwise only if something changed
        if (label != self.last_label or
            position != self.last_position or
            distance != self.last_distance):
            return True

        return False

    def update(self, label, pos, dist):
        self.last_label = label
        self.last_position = pos
        self.last_distance = dist
        self.last_time = time.time()

# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    print("Loading YOLOv8s...")
    model = YOLO("yolov8s.pt")   # 🔥 upgraded model

    cap = cv2.VideoCapture(0)

    cap.set(3, FRAME_WIDTH)
    cap.set(4, FRAME_HEIGHT)

    speak_state = SpeakState()

    prev_time = time.time()

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        h, w = frame.shape[:2]
        frame_area = w * h

        results = model(frame, verbose=False)[0]

        detections = []

        for box in results.boxes:
            conf = float(box.conf[0])
            if conf < CONFIDENCE_THRESHOLD:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0])
            label = model.names[int(box.cls[0])]

            area = (x2 - x1) * (y2 - y1)
            cx = (x1 + x2) // 2

            detections.append((area, label, cx, x1, y1, x2, y2, conf))

        # sort by area (closest first)
        detections.sort(reverse=True, key=lambda x: x[0])

        priority_objects = detections[:2]  # 🔥 top 2 objects

        for i, det in enumerate(priority_objects):
            area, label, cx, x1, y1, x2, y2, conf = det

            pos = get_position(cx, w)
            dist = estimate_distance(area, frame_area)

            color = (0, 255, 255) if i == 0 else (200, 200, 200)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            text = f"{label} {int(conf*100)}% | {pos} | {dist}"
            cv2.putText(frame, text, (x1, y1-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            # 🔥 SPEECH ONLY FOR MAIN OBJECT
            if i == 0:
                if speak_state.should_speak(label, pos, dist):
                    

                    if dist == "very close":
                        msg = f"Warning! {label.capitalize()} is at the {pos} and very close. Please stop."
                    else:
                        msg = f"{label.capitalize()} is at the {pos} and {dist}"

                    speak(msg)
                    speak_state.update(label, pos, dist)

        # FPS
        curr = time.time()
        fps = 1/(curr-prev_time)
        prev_time = curr

        cv2.putText(frame, f"FPS: {int(fps)}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

        cv2.imshow("Smart Navigation AI", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()
    speech_queue.put(None)

if __name__ == "__main__":
    main()