"""
camera.py
---------
Thin, robust wrapper around Picamera2 so the rest of the application
never touches the camera API directly. Handles startup, frame capture
in BGR (OpenCV-friendly) format, and clean shutdown.
"""

from __future__ import annotations
import numpy as np

import config
from utils import setup_logging

logger = setup_logging(__name__)


class Camera:
    """
    Wraps a Raspberry Pi Camera Module (via Picamera2) and exposes a
    simple `read()` -> BGR numpy frame interface, similar to cv2.VideoCapture,
    so it can be swapped out easily (e.g. for testing on a laptop webcam).
    """

    def __init__(self, resolution: tuple[int, int] = None):
        self.resolution = resolution or config.CAMERA_RESOLUTION
        self._picam2 = None
        self._started = False

    def start(self) -> None:
        """Initialize and start the camera. Raises RuntimeError on failure."""
        try:
            from picamera2 import Picamera2  # imported here so the module can
            # still be imported on a non-Pi machine (e.g. for unit testing utils.py)
        except ImportError as exc:
            raise RuntimeError(
                "picamera2 is not installed. Install it with "
                "'sudo apt install -y python3-picamera2' on the Raspberry Pi."
            ) from exc

        try:
            self._picam2 = Picamera2()
            video_config = self._picam2.create_video_configuration(
                main={"size": self.resolution, "format": "RGB888"},
                controls={"FrameRate": config.CAMERA_FRAMERATE},
            )
            self._picam2.configure(video_config)
            self._picam2.start()
            self._started = True
            logger.info("Camera started at resolution %s", self.resolution)
        except Exception as exc:
            raise RuntimeError(f"Failed to start camera: {exc}") from exc

    def read(self) -> np.ndarray:
        """
        Capture a single frame as a BGR numpy array (OpenCV convention).
        Picamera2 with format 'RGB888' actually returns data in BGR byte
        order on most builds; we explicitly convert from RGB to be safe
        and explicit rather than relying on that quirk.
        """
        if not self._started or self._picam2 is None:
            raise RuntimeError("Camera.read() called before Camera.start().")

        frame_rgb = self._picam2.capture_array("main")
        # Convert RGB -> BGR for OpenCV / consistent downstream processing.
        frame_bgr = frame_rgb[:, :, ::-1].copy()
        return frame_bgr

    def stop(self) -> None:
        """Stop and release the camera. Safe to call multiple times."""
        if self._picam2 is not None and self._started:
            try:
                self._picam2.stop()
                self._picam2.close()
                logger.info("Camera stopped and released.")
            except Exception as exc:
                logger.warning("Error while stopping camera: %s", exc)
        self._started = False

    def __enter__(self) -> "Camera":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
