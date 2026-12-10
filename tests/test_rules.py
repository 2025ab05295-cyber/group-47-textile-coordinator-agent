"""Rules-layer tests: field-level errors, classification, compatibility matrix, store queries and audit log.

These call the rules directly, with no Flask or language layer.
"""

import tempfile
import unittest
from pathlib import Path

import json

from batches import BatchStore, RuleError, StorageError, classify, intake, load_policy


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


class StoreRulesTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "records.json"
        self.store = BatchStore(self.path)

    def test_same_fibre_is_compatible(self):
        self.store.register("T201", 20, {"cotton": 100})
        self.assertEqual(len(self.store.check_mix(["T201", "T103"])), 2)

    def test_cotton_and_polyester_are_incompatible(self):
        with self.assertRaisesRegex(RuleError, "incompatible"):
            self.store.check_mix(["T102", "T103"])

    def test_close_blends_mix_and_distant_blends_do_not(self):
        self.store.register("B1", 10, {"cotton": 70, "polyester": 30})
        self.store.register("B2", 10, {"cotton": 65, "polyester": 35})
        self.store.register("B3", 10, {"cotton": 40, "polyester": 60})
        self.assertEqual(len(self.store.check_mix(["B1", "B2"])), 2)
        with self.assertRaisesRegex(RuleError, "blend ratios differ"):
            self.store.check_mix(["B1", "B3"])

    def test_blend_does_not_mix_with_pure_fibre(self):
        self.store.register("B1", 10, {"cotton": 70, "polyester": 30})
        with self.assertRaisesRegex(RuleError, "incompatible"):
            self.store.check_mix(["B1", "T103"])

    def test_other_fibre_is_held_and_cannot_be_released(self):
        batch = self.store.register("W1", 10, {"wool": 100})
        self.assertEqual((batch["classification"], batch["status"]), ("OTHER", "ON_HOLD"))
        with self.assertRaisesRegex(RuleError, "cannot be released"):
            self.store.set_disposition("W1", "AVAILABLE", "looks fine")

    def test_blend_with_third_fibre_is_other(self):
        batch = self.store.register("W2", 10, {"cotton": 50, "wool": 50})
        self.assertEqual(batch["classification"], "OTHER")

    def test_lot_composition_is_weight_averaged(self):
        self.store.register("B1", 10, {"cotton": 60, "polyester": 40})
        self.store.register("B2", 30, {"cotton": 70, "polyester": 30})
        lot = self.store.create_output_lot(["B1", "B2"])
        self.assertEqual(lot["composition"], {"cotton": 67.5, "polyester": 32.5})
        self.assertEqual(lot["total_input_weight_kg"], 40)

    def test_consumed_batch_cannot_be_mixed_again(self):
        self.store.register("T201", 20, {"cotton": 100})
        self.store.create_output_lot(["T201", "T103"])
        with self.assertRaisesRegex(RuleError, "consumed"):
            self.store.create_output_lot(["T201", "T103"])

    def test_list_filter_and_lookup(self):
        self.store.set_disposition("T102", "ON_HOLD", "inspection pending")
        self.assertEqual([b["id"] for b in self.store.list_batches("ON_HOLD")], ["T102"])
        self.assertEqual(len(self.store.list_batches()), 2)
        with self.assertRaises(RuleError):
            self.store.get("NOPE1")
        with self.assertRaises(RuleError):
            self.store.list_batches("BROKEN")

    def test_audit_log_records_each_committed_change(self):
        self.store.register("T201", 20, {"cotton": 100})
        self.store.set_disposition("T201", "ON_HOLD", "label unreadable")
        with self.assertRaises(RuleError):
            self.store.register("T201", 5, {"cotton": 100})  # rejected, so not logged
        lines = [json.loads(line) for line in self.store.audit_path.read_text().splitlines()]
        self.assertEqual([line["action"] for line in lines], ["register", "disposition"])

    def test_missing_policy_file_is_reported(self):
        with self.assertRaises(StorageError):
            load_policy(self.path.parent / "missing.json")


if __name__ == "__main__":
    unittest.main()
