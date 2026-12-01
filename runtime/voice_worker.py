"""
Voice Worker background thread implementation for Part 10 — Real-Time Hardware Integration.
Listens for microphone audio in a non-blocking background thread, handles wake-word activation,
and communicates recognized VoiceCommand events to the main runtime loop via a thread-safe queue.
"""

import queue
import threading
import time
from typing import Any, Dict, Optional

from utils.config_loader import load_config
from utils.logger import logger
from voice.voice_command import VoiceCommand, parse_command_text
from voice.voice_recognizer import VoiceRecognizer



class VoiceWorker:
    """
    Thread-safe background worker running microphone audio capture and speech parsing.
    Prevents blocking the main real-time camera processing loop.
    """

    def __init__(
        self,
        voice_recognizer: Optional[VoiceRecognizer] = None,
        config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Initialize VoiceWorker with optional dependency injection.
        """
        if config is None:
            full_config = load_config()
            config_voice_act = full_config.get("voice_activation", {})
        else:
            config_voice_act = config.get("voice_activation", {})

        self.activation_enabled: bool = bool(config_voice_act.get("enabled", True))
        self.wake_word: str = str(config_voice_act.get("wake_word", "hey control")).lower().strip()

        self.voice_recognizer = (
            voice_recognizer if voice_recognizer is not None else VoiceRecognizer()
        )

        self.command_queue: queue.Queue = queue.Queue(maxsize=5)
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._stop_event: threading.Event = threading.Event()

        logger.info(
            f"VoiceWorker initialized | wake_word_enabled={self.activation_enabled}, "
            f"wake_word='{self.wake_word}'"
        )

    def start(self) -> None:
        """
        Start the background voice listener thread.
        """
        if self._running:
            logger.warning("VoiceWorker is already running.")
            return

        self._running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="VoiceWorkerThread")
        self._thread.start()
        logger.info("VoiceWorker background thread started.")

    def stop(self) -> None:
        """
        Stop the background voice listener thread and wait for join.
        """
        if not self._running:
            return

        self._running = False
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        logger.info("VoiceWorker background thread stopped.")

    def is_running(self) -> bool:
        """
        Check if the voice worker background thread is active.
        """
        return self._running and self._thread is not None and self._thread.is_alive()

    def get_latest_command(self) -> Optional[VoiceCommand]:
        """
        Retrieve and consume the latest available VoiceCommand from the queue.
        Implements consume-once semantics so commands are not re-executed on subsequent frames.
        """
        latest_cmd: Optional[VoiceCommand] = None
        try:
            # Drain queue to obtain the most recent command, discarding older backlog
            while not self.command_queue.empty():
                latest_cmd = self.command_queue.get_nowait()
                self.command_queue.task_done()
        except queue.Empty:
            return None

        if latest_cmd is not None:
            logger.info(f"VOICE WORKER: [VOICE 4] VoiceWorker retrieve = {latest_cmd.command_type.value}")

        return latest_cmd

    def _process_speech_text(self, recognized_text: Any) -> Optional[VoiceCommand]:
        """
        Check wake-word condition and parse structured VoiceCommand.
        """
        if not recognized_text or not isinstance(recognized_text, str):
            return None

        wake = self.wake_word if self.activation_enabled else ""
        cmd = parse_command_text(recognized_text, wake_word=wake)
        if cmd and cmd.is_recognized and cmd.command_type.value != "UNKNOWN":
            return cmd

        return None

    def _run_loop(self) -> None:
        """
        Main worker loop executing in the background thread.
        """
        while self._running and not self._stop_event.is_set():
            try:
                if not self.voice_recognizer.enabled:
                    time.sleep(0.5)
                    continue

                # Perform microphone listen with short timeout
                cmd = self.voice_recognizer.listen_and_recognize()
                if cmd and cmd.raw_text:
                    processed_cmd = self._process_speech_text(cmd.raw_text)
                    if processed_cmd:
                        # Put command into bounded queue, discarding oldest if full
                        if self.command_queue.full():
                            try:
                                self.command_queue.get_nowait()
                                self.command_queue.task_done()
                            except queue.Empty:
                                pass
                        self.command_queue.put(processed_cmd)
                        logger.info(f"VOICE WORKER: [VOICE 3] VoiceWorker enqueue = {processed_cmd.command_type.value}")

            except Exception as e:
                logger.warning(f"VoiceWorker exception in background loop: {e}")
                time.sleep(0.5)

            time.sleep(0.1)
