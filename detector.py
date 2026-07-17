"""
detector.py
-----------
Wraps Ultralytics YOLOv8 inference and post-processes raw results into
a clean list of Detection objects containing only the classes this
navigation aid actually cares about.
"""

from __future__ import annotations
from dataclasses import dataclass

import numpy as np

import config
from utils import setup_logging, get_horizontal_position, priority_rank

logger = setup_logging(__name__)


@dataclass
class Detection:
    """A single filtered, relevant object detection for one frame."""
    class_name: str
    confidence: float
    box: tuple[int, int, int, int]   # (x1, y1, x2, y2) in pixel coordinates
    center_x: float
    center_y: float
    position: str                     # "left" | "center" | "right"

    @property
    def priority(self) -> int:
        return priority_rank(self.class_name)


class ObjectDetector:
    """
    Loads a YOLOv8 model once and runs inference on frames, returning
    only detections that are in config.RELEVANT_CLASSES and above the
    configured confidence threshold.
    """

    def __init__(self, model_path: str = None, min_confidence: float = None):
        self.model_path = model_path or config.YOLO_MODEL_PATH
        self.min_confidence = min_confidence if min_confidence is not None else config.MIN_CONFIDENCE
        self._model = None
        self._relevant_classes = set(config.RELEVANT_CLASSES)

    def load(self) -> None:
        """Load the YOLOv8 model into memory. Call once before detect()."""
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "ultralytics is not installed. Install it with 'pip install ultralytics'."
            ) from exc

        try:
            self._model = YOLO(self.model_path)
            logger.info("YOLO model '%s' loaded successfully.", self.model_path)
        except Exception as exc:
            raise RuntimeError(f"Failed to load YOLO model '{self.model_path}': {exc}") from exc

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """
        Run inference on a single BGR frame and return a list of
        Detection objects for relevant classes only, sorted by priority
        (most important obstacle first).
        """
        if self._model is None:
            raise RuntimeError("ObjectDetector.detect() called before load().")

        frame_height, frame_width = frame.shape[:2]

        # verbose=False keeps YOLO from spamming stdout every frame.
        results = self._model.predict(
            source=frame,
            conf=self.min_confidence,
            verbose=False,
        )

        detections: list[Detection] = []

        if not results:
            return detections

        result = results[0]
        names = result.names  # dict: class_id -> class_name

        for box in result.boxes:
            class_id = int(box.cls[0])
            class_name = names.get(class_id, str(class_id))

            if class_name not in self._relevant_classes:
                continue

            confidence = float(box.conf[0])
            if confidence < self.min_confidence:
                continue

            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0]]
            center_x = (x1 + x2) / 2.0
            center_y = (y1 + y2) / 2.0
            position = get_horizontal_position(center_x, frame_width)

            detections.append(
                Detection(
                    class_name=class_name,
                    confidence=confidence,
                    box=(int(x1), int(y1), int(x2), int(y2)),
                    center_x=center_x,
                    center_y=center_y,
                    position=position,
                )
            )

        # Most important obstacle first (person > vehicle > chair > ... > others).
        detections.sort(key=lambda d: (d.priority, -d.confidence))
        return detections
