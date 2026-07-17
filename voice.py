"""
voice.py
--------
Turns detections + distance readings into short, natural spoken guidance
using espeak-ng - the way a calm human companion would talk, not a sensor
dump. Handles cooldowns, repetition suppression, and an emergency
"very close" interrupt that cuts through everything else.

Speech itself runs on a background thread + queue so a 1-2 second espeak-ng
call never blocks the camera / detection loop.
"""

from __future__ import annotations

import random
import subprocess
import threading
import queue
import time

import config
from utils import setup_logging, format_distance, significant_change

logger = setup_logging(__name__)


# Natural phrasing templates. A few variants per situation are kept so the
# guide doesn't sound like it's reading from a script every single time.
_POSITION_PHRASE = {
    "center": ["ahead", "in front of you", "right in front of you"],
    "left": ["to your left", "on your left"],
    "right": ["to your right", "on your right"],
}

_CLASS_PHRASE = {
    "person": ["Someone is {pos}."],
    "dog": ["There's a dog {pos}."],
    "cat": ["There's a cat {pos}."],
    "chair": ["There's a chair {pos}."],
    "bench": ["There's a bench {pos}."],
    "bicycle": ["There's a bicycle {pos}."],
    "motorcycle": ["There's a motorcycle {pos}."],
    "car": ["There's a car {pos}."],
    "bus": ["There's a bus {pos}."],
    "truck": ["There's a truck {pos}."],
    "door": ["You're approaching a doorway."],
    "stairs": ["There are stairs {pos}."],
}

_MOVE_GUIDANCE = {
    # If the obstacle is on one side, gently steer the person to the other side.
    "left": ["Move slightly to your right.", "Stay a little to the right."],
    "right": ["Move slightly to your left.", "Stay a little to the left."],
    # If it's dead ahead, guidance depends on how close it is (handled in code).
}

_CLEAR_PATH_PHRASES = [
    "The path is clear.",
    "Keep walking straight.",
    "You're clear to continue.",
]

_EMERGENCY_PHRASE = "Obstacle very close. Stop."


class VoiceGuide:
    """
    Speaks short, human, context-aware guidance sentences via espeak-ng.

    Call `announce(detection, distance_cm)` once per processed frame (or
    `announce_clear(distance_cm)` when nothing relevant is detected). The
    class internally decides whether it's actually time to say anything.
    """

    def __init__(self):
        self._last_class: str | None = None
        self._last_position: str | None = None
        self._last_distance_cm: float | None = None
        self._last_speech_time: float = 0.0
        self._last_clear_time: float = 0.0

        self._speech_queue: "queue.Queue[tuple[str, bool]]" = queue.Queue()
        self._stop_event = threading.Event()
        self._worker = threading.Thread(target=self._speech_worker, daemon=True)
        self._worker.start()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def announce(self, class_name: str, position: str, distance_cm: float) -> None:
        """
        Decide whether to speak about this obstacle, and if so, say it.
        Always speaks (as an interrupt) if distance_cm is below the
        "very close" safety threshold, regardless of cooldown/repetition.
        """
        now = time.monotonic()

        if distance_cm < config.VERY_CLOSE_DISTANCE_CM:
            self._speak(_EMERGENCY_PHRASE, urgent=True)
            self._last_class = class_name
            self._last_position = position
            self._last_distance_cm = distance_cm
            self._last_speech_time = now
            return

        should_speak = (
            class_name != self._last_class
            or position != self._last_position
            or significant_change(distance_cm, self._last_distance_cm)
        )

        cooldown_elapsed = (now - self._last_speech_time) >= config.SPEECH_COOLDOWN_SEC

        if should_speak and cooldown_elapsed:
            message = self._build_message(class_name, position, distance_cm)
            self._speak(message, urgent=False)
            self._last_class = class_name
            self._last_position = position
            self._last_distance_cm = distance_cm
            self._last_speech_time = now

    def announce_clear(self) -> None:
        """
        Call this when no relevant obstacle is currently detected.
        Reminds the user only occasionally, never every frame.
        """
        now = time.monotonic()
        if (now - self._last_clear_time) >= config.CLEAR_PATH_REMINDER_SEC:
            self._speak(random.choice(_CLEAR_PATH_PHRASES), urgent=False)
            self._last_clear_time = now
            # Reset "last obstacle" memory so the next real obstacle is
            # always announced immediately, without waiting on cooldown.
            self._last_class = None
            self._last_position = None
            self._last_distance_cm = None

    def shutdown(self) -> None:
        """Stop the background speech thread cleanly."""
        self._stop_event.set()
        self._speech_queue.put(("", False))  # wake the worker so it can exit
        self._worker.join(timeout=2.0)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_message(self, class_name: str, position: str, distance_cm: float) -> str:
        pos_phrase = random.choice(_POSITION_PHRASE.get(position, ["ahead"]))
        class_templates = _CLASS_PHRASE.get(class_name, ["There's something {pos}."])
        sentence = random.choice(class_templates).format(pos=pos_phrase)

        distance_phrase = f"About {format_distance(distance_cm)} away."

        guidance = ""
        if position in _MOVE_GUIDANCE:
            guidance = " " + random.choice(_MOVE_GUIDANCE[position])
        elif position == "center" and distance_cm < 100:
            # Something is dead ahead and reasonably close - actively suggest caution.
            guidance = " Slow down."

        return f"{sentence} {distance_phrase}{guidance}"

    def _speak(self, message: str, urgent: bool) -> None:
        if not message:
            return
        if urgent:
            # Clear any queued routine messages so the emergency phrase
            # is heard immediately, without a backlog playing first.
            self._flush_queue()
        self._speech_queue.put((message, urgent))

    def _flush_queue(self) -> None:
        while True:
            try:
                self._speech_queue.get_nowait()
            except queue.Empty:
                break

    def _speech_worker(self) -> None:
        """Background thread: pulls messages off the queue and speaks them one at a time."""
        while not self._stop_event.is_set():
            try:
                message, _urgent = self._speech_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            if not message:
                continue

            try:
                subprocess.run(
                    [
                        config.ESPEAK_BINARY,
                        "-v", config.VOICE_LANGUAGE,
                        "-s", str(config.VOICE_SPEED_WPM),
                        "-a", str(config.VOICE_VOLUME),
                        "-p", str(config.VOICE_PITCH),
                        message,
                    ],
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except FileNotFoundError:
                logger.error(
                    "'%s' binary not found. Install it with 'sudo apt install espeak-ng'.",
                    config.ESPEAK_BINARY,
                )
            except Exception as exc:
                logger.warning("Speech playback failed: %s", exc)
