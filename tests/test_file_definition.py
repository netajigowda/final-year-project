"""
Unit tests for FileDefinition model (Part 22).
"""

import unittest
from file.file_definition import FileDefinition


class TestFileDefinition(unittest.TestCase):
    """
    Test suite for FileDefinition data model.
    """

    def test_1_valid_file_definition_creation(self):
        f_def = FileDefinition(
            operation="CREATE_FOLDER",
            folder_name="Projects",
            overwrite=False,
        )
        self.assertEqual(f_def.operation, "CREATE_FOLDER")
        self.assertEqual(f_def.folder_name, "Projects")
        self.assertFalse(f_def.overwrite)

    def test_2_invalid_operation_raises(self):
        with self.assertRaises(ValueError):
            FileDefinition(operation="UNSUPPORTED_OP")

    def test_3_empty_operation_raises(self):
        with self.assertRaises(ValueError):
            FileDefinition(operation="")

    def test_4_operation_normalization(self):
        f_def = FileDefinition(operation="  create_file  ", file_name="notes.txt")
        self.assertEqual(f_def.operation, "CREATE_FILE")

    def test_5_to_dict_serialization(self):
        f_def = FileDefinition(
            operation="COPY_FILE",
            source="a.txt",
            destination="b.txt",
            overwrite=True,
        )
        d = f_def.to_dict()
        self.assertEqual(d["operation"], "COPY_FILE")
        self.assertEqual(d["source"], "a.txt")
        self.assertEqual(d["destination"], "b.txt")
        self.assertTrue(d["overwrite"])


if __name__ == "__main__":
    unittest.main()
