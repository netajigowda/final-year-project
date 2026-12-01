"""
Voice Recognizer Module.

Captures microphone audio, performs speech-to-text recognition via SpeechRecognition,
and returns structured VoiceCommand objects with comprehensive error handling.
"""

from typing import Any, Dict, Optional, Tuple
import speech_recognition as sr

from utils.config_loader import load_config
from utils.logger import logger
from voice.voice_command import VoiceCommand, VoiceCommandType, parse_command_text


class VoiceRecognizer:
    """
    Modular Speech Recognizer for multimodal computer control.
    Encapsulates microphone capture, speech recognition, and error handling.
    """

    def __init__(self, config_path: str = "config/config.json") -> None:
        """
        Initializes VoiceRecognizer with configuration parameters.

        Args:
            config_path (str): Path to configuration JSON file.
        """
        self.config_path = config_path
        self.config = load_config(config_path)

        voice_cfg = self.config.get("voice", {})
        self.enabled: bool = bool(voice_cfg.get("enabled", True))
        self.language: str = str(voice_cfg.get("language", "en-IN"))
        self.listen_timeout: float = float(voice_cfg.get("listen_timeout", 5))
        self.phrase_time_limit: float = float(voice_cfg.get("phrase_time_limit", 5))
        self.energy_threshold: int = int(voice_cfg.get("energy_threshold", 300))
        self.pause_threshold: float = float(voice_cfg.get("pause_threshold", 0.8))
        self.ambient_adjust_duration: float = float(voice_cfg.get("ambient_adjust_duration", 0.8))

        mic_idx = voice_cfg.get("microphone_device_index", None)
        self.microphone_device_index: Optional[int] = (
            int(mic_idx) if mic_idx is not None else None
        )

        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = self.energy_threshold
        self.recognizer.pause_threshold = self.pause_threshold

        logger.info(
            f"VoiceRecognizer initialized | enabled={self.enabled}, language='{self.language}', "
            f"timeout={self.listen_timeout}s, limit={self.phrase_time_limit}s, mic_index={self.microphone_device_index}"
        )

    def recognize_audio(
        self, audio_data: sr.AudioData
    ) -> Tuple[VoiceCommand, Dict[str, Any]]:
        """
        Converts SpeechRecognition AudioData into a VoiceCommand object.

        Args:
            audio_data (sr.AudioData): Audio data captured from microphone.

        Returns:
            Tuple[VoiceCommand, Dict[str, Any]]: (VoiceCommand result, status details)
        """
        if not audio_data or not isinstance(audio_data, sr.AudioData):
            cmd = VoiceCommand(
                VoiceCommandType.UNKNOWN,
                is_recognized=False,
                error_message="Invalid audio data provided",
            )
            return cmd, {"status": "EMPTY_AUDIO", "error": "Invalid audio data"}

        try:
            # Perform speech recognition using Google Speech Recognition service
            recognized_text = self.recognizer.recognize_google(
                audio_data, language=self.language
            )
            logger.info(f"VOICE PIPELINE: [VOICE 1] Raw speech = '{recognized_text}'")

            cmd = parse_command_text(recognized_text)
            if cmd.is_recognized:
                logger.info(f"VOICE PIPELINE: [VOICE 2] Parsed command = {cmd.command_type.value}")
            else:
                logger.info(f"VOICE PIPELINE: [VOICE 2] Command rejected = {cmd.command_type.value}, reason = {cmd.error_message}")

            return cmd, {"status": "SUCCESS", "text": recognized_text}

        except sr.UnknownValueError:
            logger.warning("Voice Recognition: Speech was unintelligible.")
            cmd = VoiceCommand(
                VoiceCommandType.UNKNOWN,
                is_recognized=False,
                error_message="Speech not understood",
            )
            return cmd, {"status": "UNKNOWN_SPEECH", "error": "Speech not understood"}

        except sr.RequestError as req_err:
            logger.error(f"Voice Recognition service request error: {req_err}")
            cmd = VoiceCommand(
                VoiceCommandType.UNKNOWN,
                is_recognized=False,
                error_message=f"Recognition service error: {req_err}",
            )
            return cmd, {"status": "SERVICE_ERROR", "error": str(req_err)}

        except Exception as err:
            logger.error(f"Unexpected error during speech recognition: {err}")
            cmd = VoiceCommand(
                VoiceCommandType.UNKNOWN,
                is_recognized=False,
                error_message=str(err),
            )
            return cmd, {"status": "ERROR", "error": str(err)}

    def listen_once(
        self, timeout: Optional[float] = None
    ) -> Tuple[VoiceCommand, Dict[str, Any]]:
        """
        Listens to microphone input for a single phrase and returns the parsed VoiceCommand.
        Handles timeouts, microphone unavailability, and service errors safely without crashing.

        Args:
            timeout (Optional[float]): Custom listen timeout in seconds.

        Returns:
            Tuple[VoiceCommand, Dict[str, Any]]: (VoiceCommand result, status dictionary)
        """
        if not self.enabled:
            cmd = VoiceCommand(
                VoiceCommandType.NONE,
                is_recognized=False,
                error_message="Voice module is disabled in configuration",
            )
            return cmd, {"status": "DISABLED", "error": "Voice disabled"}

        listen_timeout = timeout if timeout is not None else self.listen_timeout

        try:
            # Attempt capturing from configured or default Microphone source
            mic_kwargs = {}
            if self.microphone_device_index is not None:
                mic_kwargs["device_index"] = self.microphone_device_index

            with sr.Microphone(**mic_kwargs) as source:
                self.recognizer.adjust_for_ambient_noise(
                    source, duration=self.ambient_adjust_duration
                )
                logger.info("Listening for voice input...")
                audio = self.recognizer.listen(
                    source,
                    timeout=listen_timeout,
                    phrase_time_limit=self.phrase_time_limit,
                )
                return self.recognize_audio(audio)

        except (sr.WaitTimeoutError, TimeoutError):
            logger.info("Voice Recognition: Listening timed out (no speech detected).")
            cmd = VoiceCommand(
                VoiceCommandType.NONE,
                is_recognized=False,
                error_message="Listening timed out",
            )
            return cmd, {"status": "TIMEOUT", "error": "Listening timed out"}

        except (OSError, AttributeError, ValueError) as mic_err:
            logger.warning(f"Microphone unavailable or unsupported: {mic_err}")
            cmd = VoiceCommand(
                VoiceCommandType.UNKNOWN,
                is_recognized=False,
                error_message=f"Microphone error: {mic_err}",
            )
            return cmd, {"status": "MIC_UNAVAILABLE", "error": str(mic_err)}

        except Exception as e:
            logger.error(f"Unexpected error in listen_once: {e}")
            cmd = VoiceCommand(
                VoiceCommandType.UNKNOWN,
                is_recognized=False,
                error_message=str(e),
            )
            return cmd, {"status": "ERROR", "error": str(e)}

    def listen_and_recognize(
        self, timeout: Optional[float] = None
    ) -> VoiceCommand:
        """
        Listens to microphone input for a single phrase and returns the parsed VoiceCommand object.
        Convenience method wrapping listen_once.

        Args:
            timeout (Optional[float]): Custom listen timeout in seconds.

        Returns:
            VoiceCommand: Parsed voice command object.
        """
        cmd, _ = self.listen_once(timeout=timeout)
        return cmd

