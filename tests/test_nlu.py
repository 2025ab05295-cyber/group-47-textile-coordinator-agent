"""Language-understanding tests for the rule-based interpreter (owner: Shreya)."""
import unittest

from interpretation import explicit_ids, interpret_demo

CASES = [
    ("Register T101, 100% cotton, 50 kg.", "register_batch", ["T101"]),
    ("register T9", "register_batch", ["T9"]),
    ("Add T110, 70% cotton and 30% poly, 12.5 kilos", "register_batch", ["T110"]),
    ("Can I mix T101 with T102?", "check_mix", ["T101", "T102"]),
    ("are these compatible: T101 and T103", "check_mix", ["T101", "T103"]),
    ("Create an output lot from T101 and T103.", "create_output_lot", ["T101", "T103"]),
    ("mix it", "create_output_lot", []),
    ("Hold T102 because the inspection is incomplete.", "set_disposition", ["T102"]),
    ("Release T102 because inspection completed.", "set_disposition", ["T102"]),
    ("Where did that lot come from?", "trace_output_lot", []),
    ("Trace LOT-001", "trace_output_lot", ["LOT-001"]),
    ("What is the status of T101?", "query_batch", ["T101"]),
    ("show T103", "query_batch", ["T103"]),
    ("List batches on hold", "list_batches", []),
    ("show all batches", "list_batches", []),
    ("Why is T104 on hold?", "explain_disposition", ["T104"]),
    ("hello there", "help", []),
    ("", "help", []),
]


class InterpreterTests(unittest.TestCase):
    def test_labelled_examples(self):
        for text, intent, ids in CASES:
            with self.subTest(text=text):
                action = interpret_demo(text)
                self.assertEqual(action["intent"], intent)
                self.assertEqual(action["ids"], ids)

    def test_register_fields(self):
        action = interpret_demo("Register T110, 70% cotton and 30% poly, 12.5 kilos")
        self.assertEqual(action["weight_kg"], 12.5)
        self.assertEqual(action["composition"], {"cotton": 70.0, "polyester": 30.0})

    def test_unknown_composition_is_empty_dict_and_missing_is_none(self):
        self.assertEqual(interpret_demo("Register T7, unknown composition, 10 kg")["composition"], {})
        self.assertIsNone(interpret_demo("Register T7, 10 kg")["composition"])

    def test_list_status_filters(self):
        self.assertEqual(interpret_demo("list batches on hold")["status"], "ON_HOLD")
        self.assertEqual(interpret_demo("which batches are available")["status"], "AVAILABLE")
        self.assertIsNone(interpret_demo("list all batches")["status"])

    def test_disposition_reason_is_extracted(self):
        action = interpret_demo("Hold T102 because the label is torn")
        self.assertEqual((action["status"], action["reason"]), ("ON_HOLD", "the label is torn"))

    def test_identifier_extraction_is_case_insensitive(self):
        self.assertEqual(explicit_ids("can i mix t101 with t102"), ["T101", "T102"])

    def test_repeated_fibre_is_reported(self):
        action = interpret_demo("Register T8, 50% cotton and 50% cotton, 5 kg")
        self.assertEqual((action["composition"], action["error"]), (None, "List each fibre only once."))

    def test_fibre_alias_counts_as_the_same_fibre(self):
        self.assertEqual(interpret_demo("Register T8, 50% poly and 50% polyester, 5 kg")["error"], "List each fibre only once.")


if __name__ == "__main__":
    unittest.main()

