# AI-Based Smart Navigation System for Blind Users

A wearable, chest-mounted navigation assistant built on a Raspberry Pi 4,
combining real-time object detection (YOLOv8) with ultrasonic distance
sensing (HC-SR04) to give visually impaired users short, natural spoken
guidance about what's ahead of them - the way a companion walking beside
them would describe the path.

---

## 1. Project Overview

The device is worn on the chest. A camera continuously watches the space
ahead; a YOLOv8n model detects objects that matter for mobility (people,
vehicles, chairs, doors, animals, etc.) while ignoring everything else. An
ultrasonic sensor measures the exact distance straight ahead. The system
fuses both signals and speaks short, human-sounding guidance through
earphones - e.g. *"Someone is ahead. About 90 centimeters away. Slow down."*
- instead of reading out raw detection labels.

Speech is deliberately restrained: the same message is never repeated
every frame, only the single most important obstacle is announced when
several are visible, and a hard "Obstacle very close. Stop." interrupt can
always cut through, no matter what else is happening.

---

## 2. Architecture

```
 ┌────────────┐     ┌───────────────┐     ┌──────────────┐
 │  Camera    │────▶│  ObjectDetector│────▶│              │
 │ (Picamera2)│     │   (YOLOv8n)    │     │              │
 └────────────┘     └───────────────┘     │  Navigation   │
                                           │  Loop         │──▶ VoiceGuide ──▶ earphones
 ┌──────────────┐                         │  (main.py)    │      (espeak-ng)
 │ Ultrasonic   │────────────────────────▶│              │
 │ (HC-SR04)    │                         └──────────────┘
 └──────────────┘
```

* **camera.py** - starts/stops the Pi camera and returns BGR frames.
* **detector.py** - runs YOLOv8n, keeps only relevant classes, computes
  bounding-box center and left/center/right position, sorts by priority.
* **ultrasonic.py** - wraps `gpiozero.DistanceSensor` for the HC-SR04,
  returns distance in centimeters, polled independently of the video loop.
* **voice.py** - decides *whether* to speak (cooldown, repetition,
  significant-change checks, emergency interrupt) and turns a detection
  into a natural sentence, spoken via `espeak-ng` on a background thread
  so speech never blocks frame capture.
* **main.py** - the orchestration loop: read frame → detect → read
  distance → decide/speak → repeat at ~10 FPS. Handles Ctrl+C and cleans
  up the camera, GPIO, and speech thread on exit.
* **config.py** - every tunable value (thresholds, pins, voice settings,
  priority order) in one place.
* **utils.py** - shared pure helper functions (logging setup, distance
  formatting, position classification, priority lookup).

---

## 3. Hardware Required

| Component                     | Notes                                   |
|--------------------------------|------------------------------------------|
| Raspberry Pi 4 Model B         | 4GB+ RAM recommended                    |
| Raspberry Pi Camera Module V2  | Connected via CSI ribbon cable          |
| HC-SR04 Ultrasonic Sensor      | Echo pin through a voltage divider      |
| Earphones                      | 3.5mm or USB/Bluetooth audio out         |
| Power Bank (5V/3A capable)      | For portable, chest-mounted operation   |
| Cooling Fan                    | Keeps sustained YOLO inference thermally stable |

### GPIO Connections (BCM numbering)

| HC-SR04 Pin | Raspberry Pi GPIO |
|-------------|-------------------|
| Trigger     | GPIO 23           |
| Echo        | GPIO 24 (via voltage divider - **do not** connect 5V Echo directly) |
| VCC         | 5V                |
| GND         | GND               |

---

## 4. Software Required

* Raspberry Pi OS (Bullseye/Bookworm, 64-bit recommended)
* Python 3.9+
* System packages: `python3-picamera2`, `espeak-ng`
* Python packages: `ultralytics`, `opencv-python-headless`, `numpy`,
  `gpiozero`, `RPi.GPIO` (see `requirements.txt`)

---

## 5. Installation

### 5.1 System packages

```bash
sudo apt update
sudo apt install -y python3-picamera2 espeak-ng python3-venv python3-pip
```

### 5.2 Virtual environment

Picamera2 is installed system-wide via apt, so create the virtual
environment **with access to system site-packages** so it can still see it:

```bash
cd ~/smart-navigation-system
python3 -m venv --system-site-packages venv
source venv/bin/activate
```

### 5.3 Python packages

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

The first run will auto-download `yolov8n.pt` (~6MB) via `ultralytics`
if it isn't already present in the project folder.

---

## 6. Running

```bash
source venv/bin/activate
python3 main.py
```

You should hear the system announce guidance as objects come into view.
Press **Ctrl+C** to stop - the camera, GPIO pins, and speech thread are
all released cleanly.

Logs are written both to the console and to `navigation_system.log`.

---

## 7. Folder Structure

```
project/
├── main.py          # Entry point - the sense-think-speak loop
├── camera.py         # Picamera2 wrapper
├── detector.py        # YOLOv8 wrapper + filtering/priority logic
├── ultrasonic.py       # HC-SR04 wrapper (gpiozero)
├── voice.py            # espeak-ng guidance generation + speech queue
├── config.py            # All tunable settings
├── utils.py              # Shared helper functions
├── requirements.txt       # Python dependencies
└── README.md               # This file
```

---

## 8. Configuration

All tunables live in `config.py`, including:

* `MIN_CONFIDENCE` - detection confidence threshold
* `RELEVANT_CLASSES` / `PRIORITY_ORDER` - which objects matter, and in what order
* `SPEECH_COOLDOWN_SEC` - minimum gap between routine announcements
* `VERY_CLOSE_DISTANCE_CM` - emergency stop threshold
* `CAMERA_RESOLUTION`, `TARGET_FPS` - performance tuning
* `VOICE_SPEED_WPM`, `VOICE_VOLUME`, `VOICE_PITCH`, `VOICE_LANGUAGE` - speech tuning

---

## 9. Future Improvements

* Fine-tune a custom YOLO model on `stairs` and `door` classes (not native
  COCO categories) for genuine detection of those objects instead of
  relying on a fine-tuned drop-in replacement.
* Add haptic (vibration motor) feedback as a redundant, silent channel for
  very-close warnings in noisy environments.
* Fuse GPS + a mapping service for outdoor turn-by-turn navigation on top
  of the short-range obstacle guidance.
* Add a companion mobile app for remote check-ins by a caregiver.
* Explore stereo ultrasonic or a ToF sensor array for basic left/right
  distance sensing, rather than only straight-ahead.
