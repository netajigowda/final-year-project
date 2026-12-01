"""
Voice recognition package for Intelligent Multimodal Computer Control.
"""
from voice.voice_command import VoiceCommand, VoiceCommandType, parse_command_text, normalize_speech_text
from voice.voice_recognizer import VoiceRecognizer

__all__ = [
    "VoiceRecognizer",
    "VoiceCommand",
    "VoiceCommandType",
    "parse_command_text",
    "normalize_speech_text",
]
