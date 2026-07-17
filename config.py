"""
config.py
---------
Central configuration for the Smart Navigation System.

Every tunable knob in the project lives here so the rest of the
codebase never hard-codes a "magic number". Change values here,
not inside the logic files.
"""

# --------------------------------------------------------------------------
# CAMERA SETTINGS
# --------------------------------------------------------------------------
CAMERA_RESOLUTION = (640, 480)   # (width, height) - keep low for Pi 4 real-time perf
CAMERA_FRAMERATE = 30            # requested sensor framerate (actual loop rate is lower)

# --------------------------------------------------------------------------
# YOLO / DETECTION SETTINGS
# --------------------------------------------------------------------------
YOLO_MODEL_PATH = "yolov8n.pt"   # nano model -> best speed/accuracy tradeoff on Pi 4
MIN_CONFIDENCE = 0.45            # detections below this confidence are discarded

# Only these COCO class names are considered "relevant" for a mobility aid.
# Anything else YOLO detects (tv, laptop, potted plant, etc.) is ignored.
# NOTE: "stairs" and "door" are not native COCO classes. YOLOv8n (COCO-trained)
# cannot detect them out of the box. They are kept here so that if you later
# fine-tune / swap in a custom model that DOES output these classes, the
# pipeline picks them up with zero code changes. With the stock yolov8n.pt
# they will simply never fire.
RELEVANT_CLASSES = [
    "person",
    "chair",
    "bench",
    "bicycle",
    "motorcycle",
    "car",
    "bus",
    "truck",
    "dog",
    "cat",
    "stairs",
    "door",
]

# Obstacle priority - lower index = spoken first when multiple objects qualify.
# Any relevant class not listed here falls back to the "others" priority (last).
PRIORITY_ORDER = [
    "person",
    "car",
    "bus",
    "truck",
    "motorcycle",
    "bicycle",
    "chair",
    "bench",
    "dog",
    "cat",
    "door",
    "stairs",
]

# --------------------------------------------------------------------------
# ULTRASONIC (HC-SR04) SETTINGS
# --------------------------------------------------------------------------
ULTRASONIC_TRIGGER_PIN = 23      # BCM numbering
ULTRASONIC_ECHO_PIN = 24         # BCM numbering (voltage divider already on hardware)
ULTRASONIC_MAX_DISTANCE_M = 4.0  # gpiozero DistanceSensor max_distance (meters)
ULTRASONIC_QUEUE_LEN = 5         # samples averaged internally by gpiozero for stability

# --------------------------------------------------------------------------
# DISTANCE / SAFETY THRESHOLDS (all in centimeters)
# --------------------------------------------------------------------------
VERY_CLOSE_DISTANCE_CM = 30       # below this -> emergency "Stop" interrupt
DISTANCE_CHANGE_THRESHOLD_CM = 20 # re-announce if distance shifts by more than this

# --------------------------------------------------------------------------
# LEFT / CENTER / RIGHT ZONES
# --------------------------------------------------------------------------
# The frame width is split into three zones based on the object's bbox center.
LEFT_ZONE_RATIO = 0.35    # 0.0 - 0.35 of frame width -> "left"
RIGHT_ZONE_RATIO = 0.65   # 0.65 - 1.0 of frame width -> "right"
                          # everything in between -> "center"

# --------------------------------------------------------------------------
# VOICE / SPEECH SETTINGS
# --------------------------------------------------------------------------
ESPEAK_BINARY = "espeak-ng"
VOICE_SPEED_WPM = 165        # words per minute (espeak-ng -s)
VOICE_VOLUME = 100           # 0-200 (espeak-ng -a)
VOICE_PITCH = 50             # 0-99  (espeak-ng -p)
VOICE_LANGUAGE = "en-us"

SPEECH_COOLDOWN_SEC = 2.0    # minimum gap between two *routine* announcements
CLEAR_PATH_REMINDER_SEC = 8.0  # say "path is clear" at most this often when nothing is around

# --------------------------------------------------------------------------
# MAIN LOOP / PERFORMANCE
# --------------------------------------------------------------------------
TARGET_FPS = 10
FRAME_INTERVAL_SEC = 1.0 / TARGET_FPS
ULTRASONIC_POLL_INTERVAL_SEC = 0.15   # HC-SR04 read cadence (independent of frame rate)

# --------------------------------------------------------------------------
# LOGGING
# --------------------------------------------------------------------------
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_FILE = "navigation_system.log"
