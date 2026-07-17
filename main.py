"""
main.py
-------
Entry point for the AI-Based Smart Navigation System.

Ties together:
    Camera          -> continuous BGR frames
    ObjectDetector   -> filtered, priority-sorted YOLOv8 detections
    UltrasonicSensor -> straight-ahead distance in centimeters
    VoiceGuide       -> natural spoken guidance with cooldown/priority logic

Run with:
    python3 main.py

Stop with Ctrl+C - all hardware resources (camera, GPIO, speech thread)
are released cleanly on the way out.
"""

from __future__ import annotations

import time
import signal
import sys

import config
from camera import Camera
from detector import ObjectDetector
from ultrasonic import UltrasonicSensor
from voice import VoiceGuide
from utils import setup_logging

logger = setup_logging(__name__)


class NavigationSystem:
    """
    Orchestrates the full sense -> think -> speak loop for one wearer.
    """

    def __init__(self):
        self.camera = Camera()
        self.detector = ObjectDetector()
        self.ultrasonic = UltrasonicSensor()
        self.voice = VoiceGuide()

        self._running = False
        # Ultrasonic reading is cheap; cache it and refresh on its own cadence
        # rather than re-polling the sensor every single video frame.
        self._last_ultrasonic_poll = 0.0
        self._cached_distance_cm: float = config.ULTRASONIC_MAX_DISTANCE_M * 100.0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        logger.info("Starting Smart Navigation System...")
        self.camera.start()
        self.detector.load()
        self.ultrasonic.start()
        logger.info("All subsystems ready. Guiding the user now.")
        self._running = True

    def stop(self) -> None:
        logger.info("Shutting down Smart Navigation System...")
        self._running = False
        self.voice.shutdown()
        self.ultrasonic.stop()
        self.camera.stop()
        logger.info("Shutdown complete. Goodbye.")

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def _read_distance_cached(self) -> float:
        """Poll the HC-SR04 at its own cadence (config.ULTRASONIC_POLL_INTERVAL_SEC)."""
        now = time.monotonic()
        if (now - self._last_ultrasonic_poll) >= config.ULTRASONIC_POLL_INTERVAL_SEC:
            try:
                self._cached_distance_cm = self.ultrasonic.get_distance_cm()
            except Exception as exc:
                logger.warning("Ultrasonic read failed, keeping last known distance: %s", exc)
            self._last_ultrasonic_poll = now
        return self._cached_distance_cm

    def run(self) -> None:
        """Blocking main loop - call start() first."""
        if not self._running:
            raise RuntimeError("NavigationSystem.run() called before start().")

        frame_interval = config.FRAME_INTERVAL_SEC

        while self._running:
            loop_start = time.monotonic()

            try:
                frame = self.camera.read()
                detections = self.detector.detect(frame)
                distance_cm = self._read_distance_cached()

                if detections:
                    # detections are already priority-sorted; speak only the top one.
                    top = detections[0]
                    self.voice.announce(top.class_name, top.position, distance_cm)
                else:
                    # Nothing relevant in view - only mention a clear path
                    # occasionally, and only if nothing is dangerously close.
                    if distance_cm >= config.VERY_CLOSE_DISTANCE_CM:
                        self.voice.announce_clear()
                    else:
                        # Something is very close straight ahead even though YOLO
                        # didn't classify it (e.g. a wall, box, or unusual object).
                        self.voice.announce("obstacle", "center", distance_cm)

            except Exception as exc:
                # Never let a single bad frame / read crash the whole guide loop.
                logger.exception("Error during main loop iteration: %s", exc)

            # Maintain a steady target frame rate without busy-waiting.
            elapsed = time.monotonic() - loop_start
            sleep_time = frame_interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)


def _install_signal_handlers(system: NavigationSystem) -> None:
    """Ensure Ctrl+C (SIGINT) and SIGTERM trigger a clean shutdown."""

    def _handler(signum, frame):
        logger.info("Received signal %s - stopping.", signum)
        system.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _handler)
    signal.signal(signal.SIGTERM, _handler)


def main() -> None:
    system = NavigationSystem()
    _install_signal_handlers(system)

    try:
        system.start()
        system.run()
    except RuntimeError as exc:
        logger.error("Fatal startup error: %s", exc)
        sys.exit(1)
    except KeyboardInterrupt:
        # Fallback in case the signal handler above doesn't catch it first.
        pass
    finally:
        system.stop()


if __name__ == "__main__":
    main()
