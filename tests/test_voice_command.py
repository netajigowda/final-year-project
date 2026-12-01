"""
Unit tests for VoiceCommand model and text parsing rules.
"""

import unittest
from voice.voice_command import (
    VoiceCommand,
    VoiceCommandType,
    normalize_speech_text,
    parse_command_text,
)


class TestVoiceCommand(unittest.TestCase):
    """
    Test suite for voice command normalization and rule-based intent parsing.
    """

    def test_1_left_click(self) -> None:
        cmd1 = parse_command_text("left click")
        self.assertEqual(cmd1.command_type, VoiceCommandType.LEFT_CLICK)
        self.assertTrue(cmd1.is_recognized)

        cmd2 = parse_command_text("click")
        self.assertEqual(cmd2.command_type, VoiceCommandType.LEFT_CLICK)
        self.assertTrue(cmd2.is_recognized)

    def test_2_right_click(self) -> None:
        cmd = parse_command_text("right click")
        self.assertEqual(cmd.command_type, VoiceCommandType.RIGHT_CLICK)
        self.assertTrue(cmd.is_recognized)

    def test_3_double_click(self) -> None:
        cmd = parse_command_text("double click")
        self.assertEqual(cmd.command_type, VoiceCommandType.DOUBLE_CLICK)
        self.assertTrue(cmd.is_recognized)

    def test_4_scroll_up(self) -> None:
        cmd = parse_command_text("scroll up")
        self.assertEqual(cmd.command_type, VoiceCommandType.SCROLL_UP)
        self.assertTrue(cmd.is_recognized)

    def test_5_scroll_down(self) -> None:
        cmd = parse_command_text("scroll down")
        self.assertEqual(cmd.command_type, VoiceCommandType.SCROLL_DOWN)
        self.assertTrue(cmd.is_recognized)

    def test_6_copy(self) -> None:
        cmd = parse_command_text("copy")
        self.assertEqual(cmd.command_type, VoiceCommandType.COPY)
        self.assertTrue(cmd.is_recognized)

    def test_7_paste(self) -> None:
        cmd = parse_command_text("paste")
        self.assertEqual(cmd.command_type, VoiceCommandType.PASTE)
        self.assertTrue(cmd.is_recognized)

    def test_8_move_cursor(self) -> None:
        cmd = parse_command_text("move cursor")
        self.assertEqual(cmd.command_type, VoiceCommandType.MOVE_CURSOR)
        self.assertTrue(cmd.is_recognized)

    def test_9_stop_control(self) -> None:
        cmd = parse_command_text("stop control")
        self.assertEqual(cmd.command_type, VoiceCommandType.STOP_CONTROL)
        self.assertTrue(cmd.is_recognized)

    def test_10_search_query_extraction(self) -> None:
        cmd1 = parse_command_text("search for python")
        self.assertEqual(cmd1.command_type, VoiceCommandType.SEARCH)
        self.assertEqual(cmd1.query, "python")
        self.assertTrue(cmd1.is_recognized)

        cmd2 = parse_command_text("search weather today")
        self.assertEqual(cmd2.command_type, VoiceCommandType.SEARCH)
        self.assertEqual(cmd2.query, "weather today")
        self.assertTrue(cmd2.is_recognized)

    def test_11_unknown_command(self) -> None:
        cmd = parse_command_text("open my secret file")
        self.assertEqual(cmd.command_type, VoiceCommandType.UNKNOWN)
        self.assertFalse(cmd.is_recognized)

    def test_12_empty_input(self) -> None:
        cmd1 = parse_command_text("")
        self.assertEqual(cmd1.command_type, VoiceCommandType.UNKNOWN)
        self.assertFalse(cmd1.is_recognized)

        cmd2 = parse_command_text("   ")
        self.assertEqual(cmd2.command_type, VoiceCommandType.UNKNOWN)
        self.assertFalse(cmd2.is_recognized)

    def test_13_uppercase_input(self) -> None:
        cmd = parse_command_text("LEFT CLICK")
        self.assertEqual(cmd.command_type, VoiceCommandType.LEFT_CLICK)
        self.assertTrue(cmd.is_recognized)

    def test_14_extra_whitespace(self) -> None:
        cmd = parse_command_text("  scroll   down  ")
        self.assertEqual(cmd.command_type, VoiceCommandType.SCROLL_DOWN)
        self.assertTrue(cmd.is_recognized)

    def test_15_punctuation_normalization(self) -> None:
        cmd1 = parse_command_text("Click!")
        self.assertEqual(cmd1.command_type, VoiceCommandType.LEFT_CLICK)

        cmd2 = parse_command_text("Copy.")
        self.assertEqual(cmd2.command_type, VoiceCommandType.COPY)

    def test_wake_word_and_prefix_variations(self) -> None:
        """Verifies wake-word prefixes, polite prefixes, and filler suffix normalization."""
        # LEFT CLICK variations
        for phrase in ["left click", "hey control left click", "control left click", "please left click"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.LEFT_CLICK, f"Failed for phrase: '{phrase}'")
            self.assertTrue(cmd.is_recognized)

        # SCROLL DOWN variations
        for phrase in ["scroll down", "hey control scroll down", "control scroll down", "scroll down the cursor", "control scroll down the curs"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.SCROLL_DOWN, f"Failed for phrase: '{phrase}'")
            self.assertTrue(cmd.is_recognized)

        # SCROLL UP variations
        for phrase in ["scroll up", "hey control scroll up", "control scroll up"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.SCROLL_UP, f"Failed for phrase: '{phrase}'")
            self.assertTrue(cmd.is_recognized)

        # RIGHT CLICK variations
        for phrase in ["right click", "hey control right click", "control right click"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.RIGHT_CLICK, f"Failed for phrase: '{phrase}'")
            self.assertTrue(cmd.is_recognized)

        # DOUBLE CLICK variations
        for phrase in ["double click", "hey control double click"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.DOUBLE_CLICK, f"Failed for phrase: '{phrase}'")
            self.assertTrue(cmd.is_recognized)

        # COPY / PASTE variations
        for phrase in ["copy", "hey control copy"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.COPY, f"Failed for phrase: '{phrase}'")

        for phrase in ["paste", "hey control paste"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.PASTE, f"Failed for phrase: '{phrase}'")

        # Wake-word only inputs
        for phrase in ["hey control", "control"]:
            cmd = parse_command_text(phrase)
            self.assertEqual(cmd.command_type, VoiceCommandType.NONE, f"Failed for phrase: '{phrase}'")
            self.assertTrue(cmd.is_recognized)


if __name__ == "__main__":
    unittest.main()
