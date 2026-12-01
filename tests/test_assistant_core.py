"""
Extensive Unit Tests for AssistantCore in Part 11 — JARVIS Assistant Core Foundation.
Tests all 23 required natural-language resolution scenarios, parameter extraction,
context reference mapping, multi-step parsing, risk evaluation, and backwards compatibility.
"""

import unittest
from assistant.assistant_core import AssistantCore
from assistant.assistant_intent import AssistantIntent, RiskLevel
from voice.voice_command import VoiceCommand, VoiceCommandType


class TestAssistantCore(unittest.TestCase):
    """
    Test suite for AssistantCore natural language processing, parameter extraction,
    and backwards compatibility with Part 4 VoiceCommand pipeline.
    """

    def setUp(self) -> None:
        self.core = AssistantCore()

    def test_1_download_this(self) -> None:
        """1. 'download this' -> DOWNLOAD intent, CURRENT_ITEM target."""
        req = self.core.parse_request("download this")
        self.assertEqual(req.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req.target, "CURRENT_ITEM")
        self.assertEqual(req.context_reference, "this")

    def test_2_please_download_this_file(self) -> None:
        """2. 'please download this file' -> DOWNLOAD intent, polite prefix stripped, CURRENT_ITEM target."""
        req = self.core.parse_request("please download this file")
        self.assertEqual(req.intent, AssistantIntent.DOWNLOAD)
        self.assertEqual(req.target, "CURRENT_ITEM")
        self.assertEqual(req.normalized_text, "download this file")

    def test_3_open_chrome(self) -> None:
        """3. 'open Chrome' -> OPEN_APPLICATION intent, application='Chrome' parameter."""
        req = self.core.parse_request("open Chrome")
        self.assertEqual(req.intent, AssistantIntent.OPEN_APPLICATION)
        self.assertEqual(req.target, "Chrome")
        self.assertEqual(req.parameters.get("application"), "Chrome")

    def test_4_search_for_java_internships(self) -> None:
        """4. 'search for Java internships' -> SEARCH intent, query='Java internships' parameter."""
        req = self.core.parse_request("search for Java internships")
        self.assertEqual(req.intent, AssistantIntent.SEARCH)
        self.assertEqual(req.parameters.get("query"), "java internships")

    def test_5_create_folder_called_final_year_project(self) -> None:
        """5. 'create a folder called Final Year Project' -> CREATE_FOLDER intent, name='Final Year Project'."""
        req = self.core.parse_request("create a folder called Final Year Project")
        self.assertEqual(req.intent, AssistantIntent.CREATE_FOLDER)
        self.assertEqual(req.parameters.get("name"), "final year project")

    def test_6_rename_this_file_to_final_report(self) -> None:
        """6. 'rename this file to final report' -> RENAME_FILE intent, new_name='final report', target='CURRENT_ITEM'."""
        req = self.core.parse_request("rename this file to final report")
        self.assertEqual(req.intent, AssistantIntent.RENAME_FILE)
        self.assertEqual(req.parameters.get("new_name"), "final report")
        self.assertEqual(req.target, "CURRENT_ITEM")

    def test_7_move_it_to_my_project_folder(self) -> None:
        """7. 'move it to my project folder' -> MOVE_FILE intent, target='PREVIOUS_RESULT', destination='my project folder'."""
        req = self.core.parse_request("move it to my project folder")
        self.assertEqual(req.intent, AssistantIntent.MOVE_FILE)
        self.assertEqual(req.target, "PREVIOUS_RESULT")
        self.assertEqual(req.parameters.get("destination"), "my project folder")

    def test_8_take_a_screenshot(self) -> None:
        """8. 'take a screenshot' -> TAKE_SCREENSHOT intent."""
        req = self.core.parse_request("take a screenshot")
        self.assertEqual(req.intent, AssistantIntent.TAKE_SCREENSHOT)
        self.assertEqual(req.risk_level, RiskLevel.LOW_RISK)

    def test_9_scroll_down(self) -> None:
        """9. 'scroll down' -> SCROLL_DOWN intent, SAFE risk level."""
        req = self.core.parse_request("scroll down")
        self.assertEqual(req.intent, AssistantIntent.SCROLL_DOWN)
        self.assertEqual(req.risk_level, RiskLevel.SAFE)
        self.assertTrue(req.is_safe)

    def test_10_scroll_up(self) -> None:
        """10. 'scroll up' -> SCROLL_UP intent."""
        req = self.core.parse_request("scroll up")
        self.assertEqual(req.intent, AssistantIntent.SCROLL_UP)

    def test_11_copy_this(self) -> None:
        """11. 'copy this' -> COPY_TEXT intent, target='CURRENT_ITEM'."""
        req = self.core.parse_request("copy this")
        self.assertEqual(req.intent, AssistantIntent.COPY_TEXT)
        self.assertEqual(req.target, "CURRENT_ITEM")

    def test_12_paste_it(self) -> None:
        """12. 'paste it' -> PASTE_TEXT intent, target='PREVIOUS_RESULT'."""
        req = self.core.parse_request("paste it")
        self.assertEqual(req.intent, AssistantIntent.PASTE_TEXT)
        self.assertEqual(req.target, "PREVIOUS_RESULT")

    def test_13_delete_this_file(self) -> None:
        """13. 'delete this file' -> DELETE_FILE intent, CONFIRMATION_REQUIRED risk level."""
        req = self.core.parse_request("delete this file")
        self.assertEqual(req.intent, AssistantIntent.DELETE_FILE)
        self.assertEqual(req.target, "CURRENT_ITEM")
        self.assertEqual(req.risk_level, RiskLevel.CONFIRMATION_REQUIRED)
        self.assertTrue(req.requires_confirmation)

    def test_14_shutdown_the_laptop(self) -> None:
        """14. 'shutdown the laptop' -> SYSTEM_SHUTDOWN intent, HIGH_RISK, requires_confirmation=True, is_safe=False."""
        req = self.core.parse_request("shutdown the laptop")
        self.assertEqual(req.intent, AssistantIntent.SYSTEM_SHUTDOWN)
        self.assertEqual(req.risk_level, RiskLevel.HIGH_RISK)
        self.assertTrue(req.requires_confirmation)
        self.assertFalse(req.is_safe)

    def test_15_unknown_command(self) -> None:
        """15. Unrecognized command -> AssistantIntent.UNKNOWN, confidence=0.0."""
        req = self.core.parse_request("Do something with my computer")
        self.assertEqual(req.intent, AssistantIntent.UNKNOWN)
        self.assertEqual(req.confidence, 0.0)
        self.assertFalse(req.is_safe)

    def test_16_empty_command(self) -> None:
        """16. Empty command -> AssistantIntent.NONE."""
        req = self.core.parse_request("")
        self.assertEqual(req.intent, AssistantIntent.NONE)
        self.assertEqual(req.confidence, 0.0)

    def test_17_malformed_input(self) -> None:
        """17. Malformed input handled safely without crashing."""
        req = self.core.parse_request("!!! @@@ ### $$$")
        self.assertEqual(req.intent, AssistantIntent.NONE)

    def test_18_multi_step_command(self) -> None:
        """18. Multi-step command -> is_multi_step=True with step previews."""
        req = self.core.parse_request("Find my project report and rename it to final report")
        self.assertTrue(req.is_multi_step)
        self.assertGreaterEqual(len(req.steps_preview), 2)
        self.assertEqual(req.steps_preview[0]["intent"], "FIND_FILE")

    def test_19_parameter_extraction(self) -> None:
        """19. Parameter extraction produces expected dictionary structures."""
        req = self.core.parse_request("create a file named notes.txt")
        self.assertEqual(req.intent, AssistantIntent.CREATE_FILE)
        self.assertEqual(req.parameters.get("name"), "notes.txt")

    def test_20_current_item_reference(self) -> None:
        """20. 'this file', 'this pdf', 'the current page' map target to CURRENT_ITEM."""
        req1 = self.core.parse_request("download this pdf")
        self.assertEqual(req1.target, "CURRENT_ITEM")
        self.assertEqual(req1.parameters.get("file_type"), "PDF")

        req2 = self.core.parse_request("copy the current file")
        self.assertEqual(req2.target, "CURRENT_ITEM")

    def test_21_previous_result_reference(self) -> None:
        """21. 'it', 'that' map target to PREVIOUS_RESULT."""
        req = self.core.parse_request("paste it")
        self.assertEqual(req.target, "PREVIOUS_RESULT")
        self.assertEqual(req.context_reference, "it")

    def test_22_confirmation_classification(self) -> None:
        """22. Confirmation requirements accurately classified across risk levels."""
        safe_req = self.core.parse_request("scroll down")
        self.assertFalse(safe_req.requires_confirmation)

        confirm_req = self.core.parse_request("delete this file")
        self.assertTrue(confirm_req.requires_confirmation)

        high_risk_req = self.core.parse_request("restart the computer")
        self.assertTrue(high_risk_req.requires_confirmation)

    def test_23_from_voice_command_backwards_compatibility(self) -> None:
        """23. from_voice_command correctly maps VoiceCommand to AssistantRequest."""
        v_cmd = VoiceCommand(
            command_type=VoiceCommandType.SCROLL_DOWN,
            raw_text="hey control scroll down",
            normalized_text="scroll down",
            is_recognized=True,
        )
        req = self.core.from_voice_command(v_cmd)
        self.assertEqual(req.intent, AssistantIntent.SCROLL_DOWN)
        self.assertTrue(req.is_safe)


if __name__ == "__main__":
    unittest.main()
