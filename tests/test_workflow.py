import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.path = Path(workspace.name) / "records.json"
        self.config = {"TESTING": True, "INTERPRETER": "demo", "BATCH_DATA_FILE": self.path}
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def ask(self, message, expected="success", *, client=None):
        response = (client or self.client).post("/chat", json={"message": message})
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["status"], expected, result)
        return result["message"]

    def saved(self):
        return json.loads(self.path.read_text())

    def test_intake_context_and_trace_after_restart(self):
        self.assertIn("registered as cotton", self.ask("Register T101, 100% cotton, 50 kg."))
        self.assertIn("T101, T103", self.ask("Can I mix it with T103?"))
        self.ask("Create an output lot from those two.", "pending_approval")
        self.assertEqual(self.saved()["output_lots"], {})
        self.assertIn("LOT-001", self.ask("Confirm.", "simulated"))
        self.assertIn("T101 (50 kg received), T103 (30 kg received)", self.ask("Where did that lot come from?"))
        records = self.saved()
        self.assertEqual(records["batches"]["T101"]["weight_kg"], 50)
        self.assertEqual(records["batches"]["T101"]["status"], "CONSUMED")
        self.assertEqual(records["batches"]["T103"]["status"], "CONSUMED")
        self.assertEqual(records["output_lots"]["LOT-001"]["total_input_weight_kg"], 80)
        fresh = create_app(self.config).test_client()
        self.assertIn("T101", self.ask("Trace LOT-001", client=fresh))
        self.assertIn("consumed", self.ask("Can I mix T101 with T103?", "failed", client=fresh))

    def test_incompatible_mix_does_not_write(self):
        self.ask("Register T101, 100% cotton, 50 kg.")
        before = self.path.read_bytes()
        self.assertIn("incompatible", self.ask("Can I mix T101 with T102?", "failed"))
        self.ask("Mix T101 with T102.", "failed")
        self.assertEqual(self.path.read_bytes(), before)

    def test_mix_it_reuses_checked_pair(self):
        self.ask("mix it", "clarification")
        self.ask("Register T101, 100% cotton, 50 kg.")
        self.ask("can we mix T101 and T103?")
        message = self.ask("mix it", "pending_approval")
        self.assertIn("T101, T103", message)
        self.assertEqual(self.saved()["output_lots"], {})

        self.ask("Can we mix T101 and T102?", "failed")
        self.ask("mix it", "clarification")

    def test_confirmation_checks_latest_disposition(self):
        self.ask("Register T101, 100% cotton, 50 kg.")
        self.ask("Mix T101 with T103.", "pending_approval")
        other = self.app.test_client()
        self.ask("Hold T103 because the inspection is incomplete.", client=other)
        self.assertIn("on hold", self.ask("Confirm", "failed"))
        self.assertEqual(self.saved()["output_lots"], {})
        self.assertEqual(self.saved()["batches"]["T101"]["status"], "AVAILABLE")

    def test_hold_unknown_blend_and_release(self):
        self.ask("Register T104, unknown composition, 10 kg.")
        self.ask("Register T105, 70% cotton and 30% polyester, 15 kg.")
        self.assertIn("on hold", self.ask("Can I mix T103 with T104?", "failed"))
        self.assertIn("cannot be released", self.ask("Release T104 because inspection completed.", "failed"))
        self.ask("Hold T103 because inspection is pending.")
        self.ask("Release T103 because inspection completed.")
        batches = self.saved()["batches"]
        self.assertEqual(batches["T104"]["classification"], "UNKNOWN")
        self.assertEqual(batches["T105"]["classification"], "BLEND")
        self.assertEqual(batches["T105"]["status"], "AVAILABLE")
        self.assertEqual([event["status"] for event in batches["T103"]["disposition_history"]],
                         ["AVAILABLE", "ON_HOLD", "AVAILABLE"])

    def test_ambiguous_missing_duplicate_and_unknown_inputs(self):
        self.ask("Mix these", "clarification")
        self.ask("Register T101, 50 kg.", "clarification")
        self.assertIn("positive", self.ask("Register T101, 100% cotton, -50 kg.", "failed"))
        self.assertIn("total 100%", self.ask("Register T101, 60% cotton, 50 kg.", "failed"))
        self.assertIn("percentage", self.ask("Register T101, -100% cotton, 50 kg.", "failed"))
        self.assertIn("T999 was not found", self.ask("Can I mix T103 with T999?", "failed"))
        self.ask("Can I mix T103 with T103?", "failed")
        self.assertEqual(len(self.saved()["batches"]), 2)
        self.ask("Register T101, 100% cotton, 50 kg.")
        self.assertIn("already exists", self.ask("Register T101, 100% cotton, 40 kg.", "failed"))

    def test_cancellation_and_no_pending_confirmation(self):
        self.ask("Register T101, 100% cotton, 50 kg.")
        self.ask("Create an output lot from T101 and T103.", "pending_approval")
        self.assertIn("cancelled", self.ask("Cancel"))
        self.ask("Confirm", "clarification")
        self.assertEqual(self.saved()["output_lots"], {})

    def test_web_page_and_records(self):
        self.assertIn(b"Textile Recycling Coordinator", self.client.get("/").data)
        with self.client.get("/static/chat.js") as script:
            self.assertEqual(script.status_code, 200)
        self.assertEqual(len(self.client.get("/records").get_json()["batches"]), 2)
        self.assertEqual(self.client.post("/chat", json={"message": ""}).status_code, 400)

    def test_ollama_request_and_fallback(self):
        client = create_app({**self.config, "INTERPRETER": "ollama"}).test_client()
        model_result = {"intent": "check_mix", "ids": ["T102", "T103"]}
        fake_response = {"message": {"content": json.dumps(model_result)}}
        with patch("interpretation.urlopen", return_value=io.BytesIO(json.dumps(fake_response).encode())) as send:
            result = client.post("/chat", json={"message": "Can I mix T102 and T103?"}).get_json()
        self.assertEqual(result["interpreter"], "ollama")
        self.assertEqual(result["status"], "failed")
        self.assertIn("incompatible", result["message"])
        request = json.loads(send.call_args.args[0].data)
        self.assertEqual(request["model"], "qwen3:4b-instruct-2507-q4_K_M")
        self.assertIn("intent", request["format"]["properties"])
        with patch("interpretation.urlopen", side_effect=OSError):
            with self.assertLogs("app", level="WARNING"):
                result = client.post("/chat", json={"message": "Hold T102 because it needs inspection."}).get_json()
        self.assertEqual(result["interpreter"], "fallback")
        self.assertEqual(result["status"], "success")
        self.assertEqual(self.saved()["batches"]["T102"]["status"], "ON_HOLD")


if __name__ == "__main__":
    unittest.main()

