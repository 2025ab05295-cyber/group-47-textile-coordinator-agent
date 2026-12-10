"""Interpretation checks: IDs in free text, stated-field verification, units, duplicates."""

import io
import json
import unittest
from unittest.mock import patch

from interpretation import OllamaInterpreter, explicit_ids, interpret_demo, parse_weight, verify_fields


def model_reply(action):
    return io.BytesIO(json.dumps({"message": {"content": json.dumps(action)}}).encode())


class InterpretationTests(unittest.TestCase):
    def setUp(self):
        self.model = OllamaInterpreter("http://127.0.0.1:11434", "test-model", timeout=5)

    def call(self, message, action):
        with patch("interpretation.urlopen", return_value=model_reply(action)):
            return self.model(message)

    def test_ids_in_reason_or_supplier_are_not_records(self):
        self.assertEqual(explicit_ids("Hold T102 because the Q4 audit failed"), ["T102"])
        self.assertEqual(explicit_ids("Register T113, 100% cotton, 25 kg from supplier B2B"), ["T113"])
        self.assertEqual(explicit_ids("Create an output lot from T101 and T103"), ["T101", "T103"])
        action = interpret_demo("Hold T102 because the Q4 audit failed")
        self.assertEqual((action["ids"], action["reason"]), (["T102"], "the Q4 audit failed"))

    def test_model_ids_checked_against_request_text(self):
        action = self.call("Hold T102 because the Q4 audit failed",
                           {"intent": "set_disposition", "ids": ["T102"], "status": "ON_HOLD", "reason": "the Q4 audit failed"})
        self.assertEqual(action["reason"], "the Q4 audit failed")

    def test_invented_reason_is_dropped(self):
        action = self.call("Hold T102", {"intent": "set_disposition", "ids": ["T102"], "status": "ON_HOLD", "reason": "Quality issue"})
        self.assertIsNone(action["reason"])

    def test_paraphrased_reason_replaced_by_operator_words(self):
        action = self.call("Hold T102 because the inspection is incomplete.",
                           {"intent": "set_disposition", "ids": ["T102"], "status": "ON_HOLD", "reason": "Inspection pending"})
        self.assertEqual(action["reason"], "the inspection is incomplete")

    def test_invented_composition_and_weight_are_dropped(self):
        action = self.call("Register T120, cotton, 40 kg",
                           {"intent": "register_batch", "ids": ["T120"], "weight_kg": 40, "composition": {"cotton": 100}})
        self.assertIsNone(action["composition"])
        self.assertEqual(action["weight_kg"], 40)
        action = self.call("Register T121, 100% cotton",
                           {"intent": "register_batch", "ids": ["T121"], "weight_kg": 50, "composition": {"cotton": 100}})
        self.assertIsNone(action["weight_kg"])
        self.assertEqual(action["composition"], {"cotton": 100})

    def test_unknown_composition_needs_the_word(self):
        self.assertEqual(verify_fields({"composition": {}}, "Register T104, unknown composition, 10 kg")["composition"], {})
        self.assertIsNone(verify_fields({"composition": {}}, "Register T104, 10 kg")["composition"])

    def test_invented_status_is_dropped(self):
        self.assertIsNone(verify_fields({"status": "REJECTED"}, "Hold T102 because wet")["status"])
        self.assertEqual(verify_fields({"status": "ON_HOLD"}, "Hold T102 because wet")["status"], "ON_HOLD")

    def test_weight_units(self):
        self.assertEqual(parse_weight("2 tonnes"), 2000)
        self.assertEqual(parse_weight("20 kilograms"), 20)
        self.assertEqual(parse_weight("1.5 t of polyester"), 1500)
        self.assertEqual(parse_weight("50kg"), 50)
        self.assertIsNone(parse_weight("50 bales"))

    def test_duplicate_fibre_reported(self):
        action = interpret_demo("Register T110, 50% cotton, 50% cotton, 20 kg")
        self.assertEqual(action["error"], "List each fibre only once.")
        self.assertIsNone(action["composition"])

    def test_timeout_is_used(self):
        with patch("interpretation.urlopen", return_value=model_reply({"intent": "help", "ids": []})) as send:
            self.model("hello")
        self.assertEqual(send.call_args.kwargs["timeout"], 5)


if __name__ == "__main__":
    unittest.main()
