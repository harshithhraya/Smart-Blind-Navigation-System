"""
utils.py
--------
Small, pure, stateless helper functions shared across the project.
Keeping these here avoids duplicating logic inside detector.py / voice.py.
"""

from __future__ import annotations
import logging
import config


def setup_logging(name: str) -> logging.Logger:
    """
    Create and return a configured logger that writes to both console
    and a rotating log file. Every module calls this once with its
    own __name__ so log lines are easy to trace back to their source.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Logger already configured (e.g. re-imported) - avoid duplicate handlers.
        return logger

    logger.setLevel(getattr(logging, config.LOG_LEVEL, logging.INFO))
    formatter = logging.Formatter(config.LOG_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    try:
        file_handler = logging.FileHandler(config.LOG_FILE)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        # If the filesystem is read-only or the path isn't writable, keep
        # going with console-only logging rather than crashing the app.
        logger.warning("Could not open log file '%s' - continuing with console logging only.", config.LOG_FILE)

    return logger


def get_horizontal_position(box_center_x: float, frame_width: int) -> str:
    """
    Classify a bounding-box's horizontal center into 'left', 'center' or 'right'
    based on the ratios defined in config.py.
    """
    ratio = box_center_x / frame_width
    if ratio < config.LEFT_ZONE_RATIO:
        return "left"
    if ratio > config.RIGHT_ZONE_RATIO:
        return "right"
    return "center"


def format_distance(distance_cm: float) -> str:
    """
    Convert a raw centimeter distance into a natural spoken phrase.
    < 100 cm  -> "72 centimeters"
    >= 100 cm -> "1.3 meters"  (rounded to 1 decimal place)
    """
    if distance_cm < 100:
        return f"{int(round(distance_cm))} centimeters"

    meters = distance_cm / 100.0
    # Round to 1 decimal; drop the decimal if it's a whole number (e.g. "2 meters").
    meters_rounded = round(meters, 1)
    if meters_rounded == int(meters_rounded):
        return f"{int(meters_rounded)} meters"
    return f"{meters_rounded} meters"


def priority_rank(class_name: str) -> int:
    """
    Return the priority rank of a detected class (lower = spoken first).
    Classes not present in config.PRIORITY_ORDER are treated as lowest priority.
    """
    try:
        return config.PRIORITY_ORDER.index(class_name)
    except ValueError:
        return len(config.PRIORITY_ORDER)


def significant_change(
    new_distance_cm: float,
    old_distance_cm: float | None,
    threshold_cm: float = None,
) -> bool:
    """
    True if the distance changed enough to be worth re-announcing.
    A None old_distance always counts as a significant change (first reading).
    """
    if old_distance_cm is None:
        return True
    threshold = threshold_cm if threshold_cm is not None else config.DISTANCE_CHANGE_THRESHOLD_CM
    return abs(new_distance_cm - old_distance_cm) >= threshold
