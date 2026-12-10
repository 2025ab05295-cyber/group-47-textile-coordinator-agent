"""Traceability in both directions, including after a restart."""

import tempfile
import unittest
from pathlib import Path

from app import create_app


class TraceabilityTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.config = {"TESTING": True, "INTERPRETER": "demo", "BATCH_DATA_FILE": Path(workspace.name) / "records.json"}
        self.client = create_app(self.config).test_client()

    def ask(self, message, expected="success", client=None):
        result = (client or self.client).post("/chat", json={"message": message}).get_json()
        self.assertEqual(result["status"], expected, result)
        return result["message"]

    def test_batch_traces_forward_to_its_lot(self):
        self.ask("Register T101, 100% cotton, 50 kg.")
        self.ask("Mix T101 with T103.", "pending_approval")
        self.ask("Confirm", "simulated")
        message = self.ask("Trace T101")
        self.assertIn("T101 (50 kg received", message)
        self.assertIn("consumed into LOT-001", message)
        self.assertIn("80 kg total input", message)
        # "that lot" now refers to the lot found by the forward trace.
        self.assertIn("LOT-001 traces back to T101", self.ask("Where did that lot come from?"))
        fresh = create_app(self.config).test_client()
        self.assertIn("consumed into LOT-001", self.ask("Trace T103", client=fresh))

    def test_unused_batch_and_unknown_ids(self):
        self.assertIn("has not gone into an output lot. Status: available", self.ask("Trace T102"))
        self.assertIn("No output lot or batch named T999", self.ask("Trace T999", "failed"))
        self.assertIn("Output lot LOT-009 was not found", self.ask("Trace LOT-009", "failed"))


if __name__ == "__main__":
    unittest.main()
