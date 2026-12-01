"""
Independent manual testing script for Part 4 Voice Recognition.
Tests voice command recognition from live microphone input or sample text parsing.
"""

import sys
from voice.voice_command import parse_command_text
from voice.voice_recognizer import VoiceRecognizer
from utils.logger import logger


def run_text_parser_demo() -> None:
    """
    Demonstrates rule-based parsing on sample voice phrases.
    """
    sample_phrases = [
        "left click",
        "RIGHT CLICK",
        "double click",
        "scroll up",
        "scroll down",
        "copy",
        "paste",
        "stop control",
        "move cursor",
        "search for Python tutorials",
        "search weather today",
        "open my secret application",  # Unrecognized
    ]

    print("\n=== VOICE COMMAND PARSER DEMO ===")
    for phrase in sample_phrases:
        cmd = parse_command_text(phrase)
        print(f"Input: '{phrase}'")
        print(f" -> Result: Command={cmd.command_type.value}, Query='{cmd.query}', Recognized={cmd.is_recognized}\n")


def run_live_microphone_demo() -> None:
    """
    Demonstrates single-pass live microphone capture and recognition.
    """
    print("\n=== LIVE MICROPHONE DEMO ===")
    recognizer = VoiceRecognizer()
    print("Speak a voice command into your microphone (e.g. 'left click', 'search for AI')...")

    cmd, status = recognizer.listen_once(timeout=5.0)

    print(f"\nExecution Status: {status['status']}")
    print(f"Recognized Speech: '{cmd.raw_text}'")
    print(f"Parsed Command: {cmd.command_type.value}")
    if cmd.query:
        print(f"Extracted Search Query: '{cmd.query}'")
    if cmd.error_message:
        print(f"Message/Error: {cmd.error_message}")


if __name__ == "__main__":
    run_text_parser_demo()

    if "--mic" in sys.argv:
        run_live_microphone_demo()
    else:
        print("\nTip: Run 'python demo_voice.py --mic' to test your live microphone.")
