"""Failure-injection tests: broken storage, failed writes and an unavailable model (owner: Shreya).

The point of every test here is that the app does not crash and never reports success for something that did not happen.
"""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app


class FaultTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "records.json"
        self.config = {"TESTING": True, "INTERPRETER": "demo", "BATCH_DATA_FILE": self.path}
        self.client = create_app(self.config).test_client()

    def say(self, message, expect_status, client=None):
        result = (client or self.client).post("/chat", json={"message": message}).get_json()
        self.assertEqual(result["status"], expect_status, result)
        return result["message"]

    def test_F1_damaged_record_file_is_reported_and_left_alone(self):
        self.path.write_text("{this is not json")
        text = self.say("Register T101, 100% cotton, 50 kg.", "failed")
        self.assertIn("damaged", text)
        self.assertEqual(self.path.read_text(), "{this is not json")

    def test_F2_failed_write_does_not_claim_registration(self):
        with patch("batches.os.replace", side_effect=OSError("disk full")):
            text = self.say("Register T101, 100% cotton, 50 kg.", "failed")
        self.assertIn("could not be written", text)
        ids = [b["id"] for b in self.client.get("/records").get_json()["batches"]]
        self.assertNotIn("T101", ids)

    def test_F3_failed_lot_write_keeps_sources_available(self):
        self.say("Create an output lot from T103 and T103.", "failed")  # duplicate IDs
        self.say("Register T101, 100% cotton, 50 kg.", "success")
        self.say("Create an output lot from T101 and T103.", "pending_approval")
        with patch("batches.os.replace", side_effect=OSError("disk full")):
            self.say("Confirm", "failed")
        records = self.client.get("/records").get_json()
        self.assertEqual(records["output_lots"], [])
        self.assertTrue(all(b["status"] == "AVAILABLE" for b in records["batches"]))

    def test_F4_record_file_deleted_while_running(self):
        self.path.unlink()
        self.say("What is the status of T102?", "failed")
        self.assertEqual(self.client.get("/health").get_json()["storage"], "unavailable")

    def test_F5_model_down_falls_back_and_says_so(self):
        client = create_app({**self.config, "INTERPRETER": "ollama"}).test_client()
        with patch("interpretation.urlopen", side_effect=OSError("connection refused")):
            result = client.post("/chat", json={"message": "Can I mix T102 and T103?"}).get_json()
        self.assertEqual((result["interpreter"], result["status"]), ("fallback", "failed"))

    def test_F6_model_returns_garbage_or_invented_ids(self):
        client = create_app({**self.config, "INTERPRETER": "ollama"}).test_client()
        for content in ("not json at all", json.dumps({"intent": "check_mix", "ids": ["T999", "T103"]}),
                        json.dumps({"intent": "delete_everything", "ids": []})):
            fake = io.BytesIO(json.dumps({"message": {"content": content}}).encode())
            with patch("interpretation.urlopen", return_value=fake):
                result = client.post("/chat", json={"message": "Can I mix T102 and T103?"}).get_json()
            with self.subTest(content=content):
                self.assertEqual(result["interpreter"], "fallback")

    def test_F7_audit_log_failure_does_not_undo_a_saved_change(self):
        from batches import BatchStore
        store = BatchStore(self.path)
        store.audit_path = self.path.parent  # a directory, so opening it as a file fails
        store.register("T201", 10, {"cotton": 100})
        self.assertIn("T201", store.overview()["batches"])


if __name__ == "__main__":
    unittest.main()
