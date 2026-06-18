# AI-Enabled Real-Time Obstacle Detection and Navigation Assistance System for Blind Users

## Overview

This project aims to assist visually impaired individuals by providing real-time obstacle detection and navigation guidance using Artificial Intelligence and Computer Vision techniques.

The system uses YOLOv8 object detection running on a Raspberry Pi 4 with a Pi Camera Module to identify surrounding obstacles. Detected objects are analyzed based on their position and distance, and voice feedback is provided to help users navigate safely.

---

## Features

- Real-Time Object Detection using YOLOv8
- Left, Center, and Right Position Detection
- Distance Estimation
- Voice-Based Navigation Assistance
- Raspberry Pi 4 Deployment
- Real-Time Camera Processing
- Obstacle Prioritization

---

## Hardware Components

- Raspberry Pi 4 Model B
- Raspberry Pi Camera Module V2
- HC-SR04 Ultrasonic Sensor (Planned)
- Earphones / Speaker
- Power Bank

---

## Software Stack

- Python
- OpenCV
- YOLOv8
- PyTorch
- Ultralytics
- Raspberry Pi OS

---

## Current Progress

### Completed
- Raspberry Pi Setup
- SSH Configuration
- OpenCV Installation
- PyTorch Installation
- YOLOv8 Deployment on Raspberry Pi
- Real-Time Object Detection
- Position Detection (Left, Center, Right)
- Distance Estimation
- Voice Guidance System

### In Progress
- Pi Camera Integration
- Ultrasonic Sensor Integration
- Navigation Decision Logic

---

## Project Architecture

```text
Pi Camera V2
      ↓
YOLOv8
      ↓
Object Detection
      ↓
Position Detection
      ↓
Distance Estimation
      ↓
Voice Guidance
      ↓
User
```

---

## Sample Output

```text
Person ahead.
Chair on left.
Bottle on right.
```

---

## Future Enhancements

- HC-SR04 Ultrasonic Sensor Integration
- Improved Navigation Logic
- Depth Estimation using MiDaS
- Wearable Deployment and Field Testing
- Real-Time Route Assistance

---

## Author

**Harshith H **

B.E. Information Science and Engineering  
BMS College of Engineering, Bengaluru
