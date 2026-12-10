"""Conversation checks: details carried across turns, natural confirmation, JSON errors."""

import tempfile
import unittest
from pathlib import Path

from app import create_app


class ConversationTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.path = Path(workspace.name) / "records.json"
        self.app = create_app({"TESTING": True, "INTERPRETER": "demo", "BATCH_DATA_FILE": self.path})
        self.client = self.app.test_client()

    def ask(self, message, expected="success"):
        result = self.client.post("/chat", json={"message": message}).get_json()
        self.assertEqual(result["status"], expected, result)
        return result["message"]

    def test_intake_details_carry_across_turns(self):
        message = self.ask("Register T101, 50 kg.", "clarification")
        self.assertIn("I have T101, 50 kg", message)
        self.assertIn("fibre percentages", message)
        self.assertNotIn("batch ID", message)
        self.assertIn("registered as cotton", self.ask("100% cotton"))
        self.assertEqual(self.client.get("/records").get_json()["batches"][-1]["weight_kg"], 50)

    def test_missing_id_and_weight_asked_together(self):
        message = self.ask("Register 100% polyester.", "clarification")
        self.assertIn("100% polyester", message)
        self.assertIn("the batch ID and the intake weight", message)
        self.assertIn("registered as polyester", self.ask("T150, 20 kg"))

    def test_bare_follow_up_completes_intake(self):
        self.ask("Register 100% polyester.", "clarification")
        self.assertIn("registered as polyester", self.ask("T150 20 kg"))

    def test_unknown_composition_follow_up(self):
        self.ask("Register T104, 10 kg.", "clarification")
        self.assertIn("on hold", self.ask("composition unknown"))

    def test_invalid_field_keeps_the_rest(self):
        self.assertIn("total 100%", self.ask("Register T101, 60% cotton, 50 kg.", "failed"))
        self.assertIn("registered as cotton", self.ask("100% cotton"))
        self.assertIn("already exists", self.ask("Register T101, 100% cotton, 40 kg.", "failed"))
        self.assertIn("registered as cotton", self.ask("T109"))

    def test_other_request_drops_pending_intake(self):
        self.ask("Register T101, 50 kg.", "clarification")
        self.ask("Can I mix T102 with T103?", "failed")
        self.ask("100% cotton", "clarification")  # nothing pending any more: generic help

    def test_cancel_pending_intake(self):
        self.ask("Register T101, 50 kg.", "clarification")
        self.assertIn("registration cancelled", self.ask("Cancel"))
        self.ask("100% cotton", "clarification")
        self.assertEqual(len(self.client.get("/records").get_json()["batches"]), 2)

    def test_duplicate_fibre_message(self):
        self.assertIn("List each fibre only once", self.ask("Register T110, 50% cotton, 50% cotton, 20 kg", "failed"))

    def test_yes_and_no_answer_confirmation(self):
        self.ask("Register T101, 100% cotton, 50 kg.")
        self.ask("Mix T101 with T103.", "pending_approval")
        self.assertIn("LOT-001", self.ask("yes", "simulated"))
        self.ask("Register T201, 100% polyester, 5 kg.")
        self.ask("Register T202, 100% polyester, 5 kg.")
        self.ask("Mix T201 with T202.", "pending_approval")
        self.assertIn("cancelled", self.ask("No."))
        self.assertEqual(len(self.client.get("/records").get_json()["output_lots"]), 1)

    def test_errors_are_json(self):
        response = self.client.post("/chat", data="x" * 9000, content_type="application/json")
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.get_json()["status"], "failed")
        self.assertEqual(self.client.get("/missing").get_json()["status"], "failed")
        self.assertEqual(self.client.get("/chat").status_code, 405)
        self.path.write_text("{not json")
        response = self.client.get("/records")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["status"], "failed")
        # The reply names the problem and says nothing was changed; it never claims success.
        self.assertEqual(self.ask("Can I mix T102 with T103?", "failed"),
                         "The record file is unavailable or damaged. Nothing was changed.")

    def test_wrongly_shaped_records_do_not_crash(self):
        self.path.write_text("{}")
        self.assertEqual(self.client.get("/records").status_code, 503)
        self.ask("Register T101, 100% cotton, 50 kg.", "failed")


if __name__ == "__main__":
    unittest.main()
