"""
Unit tests for FileVerifier post-execution verification (Part 22).
"""

import os
import tempfile
import unittest
from pathlib import Path
from file.file_policy import FilePolicy
from file.file_result import FileResult
from file.file_verifier import FileVerifier


class TestFileVerifier(unittest.TestCase):
    """
    Test suite for FileVerifier filesystem verification logic.
    """

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.tmp_dir.name).resolve()
        self.policy = FilePolicy(base_dir=self.base_path, config={"allowed_roots": [str(self.base_path)]})
        self.verifier = FileVerifier(policy=self.policy)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_1_verify_create_folder_success(self):
        folder_p = self.base_path / "test_folder"
        folder_p.mkdir(parents=True, exist_ok=True)
        res = FileResult(success=True, operation="CREATE_FOLDER", path=str(folder_p), executed=True)
        v_res = self.verifier.verify(res)
        self.assertTrue(v_res.verified)
        self.assertTrue(v_res.success)

    def test_2_verify_create_folder_missing_fails(self):
        missing_p = self.base_path / "non_existent_folder"
        res = FileResult(success=True, operation="CREATE_FOLDER", path=str(missing_p), executed=True)
        v_res = self.verifier.verify(res)
        self.assertFalse(v_res.verified)
        self.assertFalse(v_res.success)

    def test_3_verify_create_file_success(self):
        file_p = self.base_path / "test_file.txt"
        file_p.write_text("hello", encoding="utf-8")
        res = FileResult(success=True, operation="CREATE_FILE", path=str(file_p), executed=True)
        v_res = self.verifier.verify(res)
        self.assertTrue(v_res.verified)

    def test_4_verify_move_file_success(self):
        src_p = self.base_path / "old.txt"
        dest_p = self.base_path / "new.txt"
        dest_p.write_text("data", encoding="utf-8")
        # src_p absent, dest_p present -> valid move verification
        res = FileResult(success=True, operation="MOVE_FILE", source=str(src_p), destination=str(dest_p), executed=True)
        v_res = self.verifier.verify(res)
        self.assertTrue(v_res.verified)


if __name__ == "__main__":
    unittest.main()
