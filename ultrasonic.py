"""
ultrasonic.py
-------------
Wraps the HC-SR04 ultrasonic sensor via gpiozero's DistanceSensor.
Provides distance readings in centimeters, straight ahead of the wearer.
"""

from __future__ import annotations

import config
from utils import setup_logging

logger = setup_logging(__name__)


class UltrasonicSensor:
    """
    Thin wrapper around gpiozero.DistanceSensor.

    gpiozero already averages multiple echo readings internally (queue_len)
    and handles the trigger/echo timing, so this class just exposes a
    clean, unit-converted `get_distance_cm()` call and lifecycle management.
    """

    def __init__(
        self,
        trigger_pin: int = None,
        echo_pin: int = None,
        max_distance_m: float = None,
    ):
        self.trigger_pin = trigger_pin if trigger_pin is not None else config.ULTRASONIC_TRIGGER_PIN
        self.echo_pin = echo_pin if echo_pin is not None else config.ULTRASONIC_ECHO_PIN
        self.max_distance_m = max_distance_m if max_distance_m is not None else config.ULTRASONIC_MAX_DISTANCE_M
        self._sensor = None

    def start(self) -> None:
        """Initialize the DistanceSensor. Raises RuntimeError on failure."""
        try:
            from gpiozero import DistanceSensor
        except ImportError as exc:
            raise RuntimeError(
                "gpiozero is not installed. Install it with 'pip install gpiozero'."
            ) from exc

        try:
            self._sensor = DistanceSensor(
                echo=self.echo_pin,
                trigger=self.trigger_pin,
                max_distance=self.max_distance_m,
                queue_len=config.ULTRASONIC_QUEUE_LEN,
            )
            logger.info(
                "Ultrasonic sensor ready (trigger=GPIO%d, echo=GPIO%d).",
                self.trigger_pin,
                self.echo_pin,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize HC-SR04 sensor: {exc}") from exc

    def get_distance_cm(self) -> float:
        """
        Return the current distance reading in centimeters.
        gpiozero's `.distance` property returns meters (0.0 - max_distance_m),
        clamped at max_distance when nothing is in range.
        """
        if self._sensor is None:
            raise RuntimeError("UltrasonicSensor.get_distance_cm() called before start().")
        return self._sensor.distance * 100.0

    def stop(self) -> None:
        """Release GPIO resources. Safe to call multiple times."""
        if self._sensor is not None:
            try:
                self._sensor.close()
                logger.info("Ultrasonic sensor GPIO released.")
            except Exception as exc:
                logger.warning("Error while closing ultrasonic sensor: %s", exc)
        self._sensor = None

    def __enter__(self) -> "UltrasonicSensor":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
