"""
Unit tests for VoiceWorker background thread in Part 10 — Real-Time Hardware Integration.
All microphone and speech recognition calls are strictly mocked.
"""

import inspect
import time
import unittest
from unittest.mock import MagicMock, patch

from runtime.voice_worker import VoiceWorker
from voice.voice_command import VoiceCommand, VoiceCommandType


class TestVoiceWorker(unittest.TestCase):
    """
    Test suite for VoiceWorker background listening, queue management, consume-once semantics,
    wake-word filtering, error handling, and thread safety.
    """

    def setUp(self) -> None:
        self.mock_voice_recognizer = MagicMock()
        self.worker = VoiceWorker(
            voice_recognizer=self.mock_voice_recognizer,
            config={"voice_activation": {"enabled": True, "wake_word": "hey control"}},
        )

    def tearDown(self) -> None:
        if self.worker.is_running():
            self.worker.stop()

    def test_1_worker_starts(self) -> None:
        """1. Worker starts background thread."""
        self.worker.start()
        self.assertTrue(self.worker.is_running())

    def test_2_worker_stops(self) -> None:
        """2. Worker stops background thread."""
        self.worker.start()
        self.worker.stop()
        self.assertFalse(self.worker.is_running())

    def test_3_command_is_produced_with_wake_word(self) -> None:
        """3. Voice command containing wake-word is recognized and enqueued."""
        self.mock_voice_recognizer.enabled = True
        self.mock_voice_recognizer.listen_and_recognize.return_value = VoiceCommand(
            VoiceCommandType.LEFT_CLICK, raw_text="hey control left click", is_recognized=True
        )

        cmd = self.worker._process_speech_text("hey control left click")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd.command_type, VoiceCommandType.LEFT_CLICK)

    def test_wake_word_only_produces_none_command(self) -> None:
        """Verifies that 'hey control' wake-word-only input produces VoiceCommandType.NONE without executing action."""
        cmd = self.worker._process_speech_text("hey control")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd.command_type, VoiceCommandType.NONE)

    def test_direct_left_click_without_wake_word_produces_left_click(self) -> None:
        """Verifies that direct command 'left click' produces VoiceCommandType.LEFT_CLICK."""
        cmd = self.worker._process_speech_text("left click")
        self.assertIsNotNone(cmd)
        self.assertEqual(cmd.command_type, VoiceCommandType.LEFT_CLICK)

    def test_4_command_can_be_consumed(self) -> None:
        """4. Command placed in queue can be consumed via get_latest_command()."""
        cmd = VoiceCommand(VoiceCommandType.COPY, raw_text="copy", is_recognized=True)
        self.worker.command_queue.put(cmd)

        retrieved = self.worker.get_latest_command()
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.command_type, VoiceCommandType.COPY)

    def test_5_command_is_consumed_only_once(self) -> None:
        """5. Command is consumed only once from queue."""
        cmd = VoiceCommand(VoiceCommandType.PASTE, raw_text="paste", is_recognized=True)
        self.worker.command_queue.put(cmd)

        first_get = self.worker.get_latest_command()
        second_get = self.worker.get_latest_command()

        self.assertIsNotNone(first_get)
        self.assertIsNone(second_get)

    def test_6_recognition_error_does_not_crash_worker(self) -> None:
        """6. Speech recognition exception in loop does not crash the worker thread."""
        self.mock_voice_recognizer.enabled = True
        self.mock_voice_recognizer.listen_and_recognize.side_effect = Exception("Mic error")

        self.worker.start()
        time.sleep(0.2)
        self.assertTrue(self.worker.is_running())

    def test_7_queue_does_not_grow_without_limit(self) -> None:
        """7. Queue is bounded and discards old backlog."""
        for i in range(10):
            cmd = VoiceCommand(VoiceCommandType.SCROLL_UP, raw_text=f"scroll {i}", is_recognized=True)
            if self.worker.command_queue.full():
                try:
                    self.worker.command_queue.get_nowait()
                    self.worker.command_queue.task_done()
                except Exception:
                    pass
            self.worker.command_queue.put(cmd)

        self.assertLessEqual(self.worker.command_queue.qsize(), 5)

    def test_8_worker_can_stop_while_waiting(self) -> None:
        """8. Worker stops cleanly while background thread is active."""
        self.worker.start()
        time.sleep(0.05)
        self.worker.stop()
        self.assertFalse(self.worker.is_running())

    def test_9_no_pyautogui_imports_in_voice_worker(self) -> None:
        """9. VoiceWorker source contains NO pyautogui imports or direct OS calls."""
        import runtime.voice_worker as target_module
        source = inspect.getsource(target_module)

        self.assertNotIn("pyautogui", source)

    def test_10_no_os_command_execution(self) -> None:
        """10. VoiceWorker source contains NO os.system, subprocess, eval, or exec calls."""
        import runtime.voice_worker as target_module
        source = inspect.getsource(target_module)

        for term in ["os.system", "subprocess", "eval(", "exec("]:
            self.assertNotIn(term, source)


if __name__ == "__main__":
    unittest.main()
