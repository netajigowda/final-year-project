"""
Unit tests for VoiceRecognizer error handling and audio processing.
Uses unittest.mock so tests do not require a real physical microphone.
"""

import unittest
from unittest.mock import MagicMock, patch
import speech_recognition as sr

from voice.voice_command import VoiceCommandType
from voice.voice_recognizer import VoiceRecognizer


class DummyAudioSource(sr.AudioSource):
    """
    Subclass of sr.AudioSource returning dummy PCM audio bytes to satisfy SpeechRecognition in unit tests.
    """

    def __init__(self) -> None:
        self.stream = MagicMock()
        self.stream.read.return_value = b"\x00" * 2048
        self.CHUNK = 1024
        self.SAMPLE_RATE = 16000
        self.SAMPLE_WIDTH = 2

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


class TestVoiceRecognizer(unittest.TestCase):
    """
    Test suite covering VoiceRecognizer initialization, microphone error handling,
    timeout handling, and speech recognition service exceptions.
    """

    def setUp(self) -> None:
        self.recognizer = VoiceRecognizer()

    def test_16_microphone_error_handling(self) -> None:
        """16. Microphone error handling: returns status MIC_UNAVAILABLE without crashing."""
        with patch("speech_recognition.Microphone", side_effect=OSError("No microphone found")):
            cmd, status = self.recognizer.listen_once(timeout=1.0)
            self.assertEqual(status["status"], "MIC_UNAVAILABLE")
            self.assertEqual(cmd.command_type, VoiceCommandType.UNKNOWN)
            self.assertFalse(cmd.is_recognized)
            self.assertIn("Microphone error", cmd.error_message)

    def test_17_timeout_handling(self) -> None:
        """17. Timeout handling: returns status TIMEOUT without crashing."""
        dummy_source = DummyAudioSource()
        with patch("speech_recognition.Microphone", return_value=dummy_source):
            with patch.object(
                self.recognizer.recognizer,
                "listen",
                side_effect=sr.WaitTimeoutError("Listening timed out"),
            ):
                cmd, status = self.recognizer.listen_once(timeout=1.0)
                self.assertEqual(status["status"], "TIMEOUT")
                self.assertEqual(cmd.command_type, VoiceCommandType.NONE)
                self.assertFalse(cmd.is_recognized)

    def test_18_speech_recognition_error_handling(self) -> None:
        """18. Speech recognition error handling: UnknownValueError & RequestError handled safely."""
        mock_audio = MagicMock(spec=sr.AudioData)

        # Test UnknownValueError (unrecognized speech)
        with patch.object(
            self.recognizer.recognizer,
            "recognize_google",
            side_effect=sr.UnknownValueError(),
        ):
            cmd, status = self.recognizer.recognize_audio(mock_audio)
            self.assertEqual(status["status"], "UNKNOWN_SPEECH")
            self.assertEqual(cmd.command_type, VoiceCommandType.UNKNOWN)
            self.assertFalse(cmd.is_recognized)

        # Test RequestError (network / service error)
        with patch.object(
            self.recognizer.recognizer,
            "recognize_google",
            side_effect=sr.RequestError("API unavailable"),
        ):
            cmd, status = self.recognizer.recognize_audio(mock_audio)
            self.assertEqual(status["status"], "SERVICE_ERROR")
            self.assertEqual(cmd.command_type, VoiceCommandType.UNKNOWN)
            self.assertFalse(cmd.is_recognized)

    def test_arbitrary_speech_not_executable(self) -> None:
        """Verifies arbitrary spoken text maps to UNKNOWN and produces no executable command."""
        mock_audio = MagicMock(spec=sr.AudioData)
        with patch.object(
            self.recognizer.recognizer,
            "recognize_google",
            return_value="random user sentence hello world",
        ):
            cmd, status = self.recognizer.recognize_audio(mock_audio)
            self.assertEqual(cmd.command_type, VoiceCommandType.UNKNOWN)
            self.assertFalse(cmd.is_recognized)

    def test_configured_microphone_device_index_passed(self) -> None:
        """Verifies configured microphone_device_index is passed to sr.Microphone."""
        dummy_source = DummyAudioSource()
        rec = VoiceRecognizer()
        rec.microphone_device_index = 1
        with patch("speech_recognition.Microphone", return_value=dummy_source) as mock_mic:
            with patch.object(rec.recognizer, "listen", side_effect=sr.WaitTimeoutError("timeout")):
                rec.listen_once(timeout=1.0)
                mock_mic.assert_called_once_with(device_index=1)

    def test_unconfigured_microphone_device_index_passed(self) -> None:
        """Verifies None microphone_device_index instantiates default sr.Microphone."""
        dummy_source = DummyAudioSource()
        rec = VoiceRecognizer()
        rec.microphone_device_index = None
        with patch("speech_recognition.Microphone", return_value=dummy_source) as mock_mic:
            with patch.object(rec.recognizer, "listen", side_effect=sr.WaitTimeoutError("timeout")):
                rec.listen_once(timeout=1.0)
                mock_mic.assert_called_once_with()

    def test_invalid_microphone_device_index_handled_safely(self) -> None:
        """Verifies invalid microphone index (ValueError/OSError) returns MIC_UNAVAILABLE safely."""
        rec = VoiceRecognizer()
        rec.microphone_device_index = 999
        with patch("speech_recognition.Microphone", side_effect=ValueError("Invalid device index")):
            cmd, status = rec.listen_once(timeout=1.0)
            self.assertEqual(status["status"], "MIC_UNAVAILABLE")
            self.assertEqual(cmd.command_type, VoiceCommandType.UNKNOWN)
            self.assertFalse(cmd.is_recognized)
            self.assertIn("Microphone error", cmd.error_message)


if __name__ == "__main__":
    unittest.main()
