"""Classification rules: each rejected intake names the field to correct."""

import tempfile
import unittest
from pathlib import Path

from batches import BatchStore, RuleError, classify, intake


class RuleTests(unittest.TestCase):
    def field(self, call, *args):
        with self.assertRaises(RuleError) as caught:
            call(*args)
        return caught.exception.field

    def test_rejected_field_is_named(self):
        self.assertEqual(self.field(classify, {"cotton": 60}), "composition")
        self.assertEqual(self.field(classify, {"cotton": -100}), "composition")
        self.assertEqual(self.field(intake, "t101", 50, {"cotton": 100}), "ids")
        self.assertEqual(self.field(intake, "T101", -5, {"cotton": 100}), "weight_kg")
        self.assertEqual(self.field(intake, "T101", float("inf"), {"cotton": 100}), "weight_kg")

    def test_duplicate_id_names_ids(self):
        with tempfile.TemporaryDirectory() as folder:
            store = BatchStore(Path(folder) / "records.json")
            self.assertEqual(self.field(store.register, "T102", 10, {"cotton": 100}), "ids")

    def test_classification_categories(self):
        self.assertEqual(classify({"cotton": 100})[0], "COTTON")
        self.assertEqual(classify({"polyester": 100})[0], "POLYESTER")
        self.assertEqual(classify({"wool": 100})[0], "OTHER")
        self.assertEqual(classify({"cotton": 70, "polyester": 30})[0], "BLEND")
        self.assertEqual(classify({})[0], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
