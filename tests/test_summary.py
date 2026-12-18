import io
import tempfile
import unittest
from pathlib import Path

from video_pipeline.processing import summarize


class SummaryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "001_frame_data.csv"
        self.output = io.StringIO()

    def test_notebook_format(self):
        self.path.write_text("h, L, E\n0,100,10\n3,102,15\n")
        summarize([self.path], self.output)
        self.assertEqual(self.output.getvalue(),
                         "video;avg_E;avg_h;avg_L\n001;12,500000;1,500000;101,000000\n")

    def test_invalid_tables(self):
        for table in ("E,h\n", "E,h,L\n", "E,h,L\n1,2\n", "E,h,L\nNaN,2,3\n"):
            with self.subTest(table=table), self.assertRaises(ValueError):
                self.path.write_text(table)
                summarize([self.path], self.output)

    def test_duplicate_ids(self):
        self.path.write_text("E,h,L\n1,2,3\n")
        with self.assertRaises(ValueError):
            summarize([self.path, self.path], self.output)
        self.assertEqual(self.output.getvalue(), "")
