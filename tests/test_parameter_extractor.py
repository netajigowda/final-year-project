"""
Unit Tests for ParameterExtractor in Part 13 — Natural Language Intent Understanding.
Tests parameter extraction, symbolic target resolution, context references,
and clarification flagging without accessing the real filesystem or OS APIs.
PURE TEST SUITE — NO OS ACTION EXECUTION OR PYAUTOGUI IMPORTS.
"""

import unittest
import inspect
from assistant.parameter_extractor import ParameterExtractor
from assistant.assistant_intent import AssistantIntent


class TestParameterExtractor(unittest.TestCase):
    """
    Test suite for ParameterExtractor parameter and target resolution logic.
    """

    def setUp(self) -> None:
        self.extractor = ParameterExtractor()

    def test_open_application_parameter(self) -> None:
        """Verifies application parameter extraction for OPEN_APPLICATION."""
        res = self.extractor.extract("open chrome", AssistantIntent.OPEN_APPLICATION)
        self.assertEqual(res.parameters.get("application"), "Chrome")
        self.assertEqual(res.target, "Chrome")

    def test_search_query_parameter(self) -> None:
        """Verifies query parameter extraction across search variations."""
        res1 = self.extractor.extract("search for java tutorials", AssistantIntent.SEARCH)
        self.assertEqual(res1.parameters.get("query"), "java tutorials")

        res2 = self.extractor.extract("look up java tutorials", AssistantIntent.SEARCH)
        self.assertEqual(res2.parameters.get("query"), "java tutorials")

        res3 = self.extractor.extract("find information about java", AssistantIntent.SEARCH)
        self.assertEqual(res3.parameters.get("query"), "java")

        res4 = self.extractor.extract("search the web for spring boot", AssistantIntent.SEARCH)
        self.assertEqual(res4.parameters.get("query"), "spring boot")

    def test_create_folder_parameter(self) -> None:
        """Verifies folder_name parameter extraction for CREATE_FOLDER."""
        res = self.extractor.extract("create a folder called projects", AssistantIntent.CREATE_FOLDER)
        self.assertEqual(res.parameters.get("folder_name"), "projects")
        self.assertEqual(res.target, "projects")

    def test_rename_file_parameter(self) -> None:
        """Verifies new_name and target extraction for RENAME_FILE."""
        res = self.extractor.extract("rename this to project report", AssistantIntent.RENAME_FILE)
        self.assertEqual(res.target, "CURRENT_ITEM")
        self.assertEqual(res.parameters.get("new_name"), "project report")

    def test_move_file_parameter(self) -> None:
        """Verifies destination and target extraction for MOVE_FILE."""
        res = self.extractor.extract("move this to documents", AssistantIntent.MOVE_FILE)
        self.assertEqual(res.target, "CURRENT_ITEM")
        self.assertEqual(res.parameters.get("destination"), "documents")

    def test_download_file_name_parameter(self) -> None:
        """Verifies file_name parameter extraction for DOWNLOAD."""
        res = self.extractor.extract("download project.pdf", AssistantIntent.DOWNLOAD)
        self.assertEqual(res.parameters.get("file_name"), "project.pdf")
        self.assertEqual(res.target, "project.pdf")

    def test_find_file_parameter(self) -> None:
        """Verifies query extraction for FIND_FILE."""
        res = self.extractor.extract("find my resume", AssistantIntent.FIND_FILE)
        self.assertEqual(res.parameters.get("query"), "resume")

    def test_symbolic_target_extraction(self) -> None:
        """Verifies mapping of contextual tokens to symbolic target codes."""
        target1, ref1 = self.extractor.extract_context_target("download this file")
        self.assertEqual(target1, "CURRENT_ITEM")
        self.assertEqual(ref1, "this file")

        target2, ref2 = self.extractor.extract_context_target("open this document")
        self.assertEqual(target2, "CURRENT_DOCUMENT")
        self.assertEqual(ref2, "this document")

        target3, ref3 = self.extractor.extract_context_target("copy the selected text")
        self.assertEqual(target3, "SELECTED_TEXT")
        self.assertEqual(ref3, "the selected text")

        target4, ref4 = self.extractor.extract_context_target("click here")
        self.assertEqual(target4, "CURRENT_SCREEN")
        self.assertEqual(ref4, "here")

    def test_context_clarification_flagging(self) -> None:
        """Verifies commands requiring context target flag requires_clarification when target is missing/ambiguous."""
        res = self.extractor.extract("download it", AssistantIntent.DOWNLOAD)
        self.assertEqual(res.context_reference, "it")
        self.assertTrue(res.requires_clarification)

    def test_safety_no_forbidden_imports(self) -> None:
        """Verifies source code of parameter_extractor contains no OS execution or pyautogui imports."""
        import assistant.parameter_extractor as module
        src = inspect.getsource(module)
        forbidden = ["pyautogui", "subprocess", "os.system", "eval(", "exec("]
        for term in forbidden:
            self.assertNotIn(term, src, f"Forbidden term '{term}' found in parameter_extractor module!")


if __name__ == "__main__":
    unittest.main()
