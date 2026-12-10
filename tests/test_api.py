"""HTTP and page tests (owner: Shreya)."""
import tempfile
import unittest
from pathlib import Path

from app import create_app


class ApiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "records.json"
        self.app = create_app({"TESTING": True, "INTERPRETER": "demo", "BATCH_DATA_FILE": self.path})
        self.client = self.app.test_client()

    def test_health_ok(self):
        body = self.client.get("/health").get_json()
        self.assertEqual((body["status"], body["storage"], body["interpreter"]), ("ok", "ok", "demo"))

    def test_health_degraded_when_record_file_is_damaged(self):
        self.path.write_text("{not json")
        body = self.client.get("/health").get_json()
        self.assertEqual((body["status"], body["storage"]), ("degraded", "unavailable"))
        self.assertEqual(self.client.get("/records").status_code, 503)

    def test_page_uses_relative_urls_for_the_lab_proxy(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('href="static/style.css"', html)
        self.assertIn('src="static/chat.js"', html)
        script = self.client.get("/static/chat.js").get_data(as_text=True)
        self.assertIn("fetch('chat'", script)
        self.assertNotIn("fetch('/chat'", script)

    def test_bad_requests_return_json_errors(self):
        self.assertEqual(self.client.get("/nowhere").get_json()["status"], "failed")
        self.assertEqual(self.client.get("/chat").status_code, 405)
        self.assertEqual(self.client.post("/chat", data="plain text").status_code, 400)
        self.assertEqual(self.client.post("/chat", json={"message": 5}).status_code, 400)
        self.assertEqual(self.client.post("/chat", json={"message": "x" * 1001}).status_code, 400)
        self.assertEqual(self.client.post("/chat", json={"message": "x" * 9000}).status_code, 413)

    def test_unknown_interpreter_setting_is_refused(self):
        with self.assertRaises(ValueError):
            create_app({"TESTING": True, "INTERPRETER": "gpt", "BATCH_DATA_FILE": self.path})

    def test_records_shape(self):
        body = self.client.get("/records").get_json()
        self.assertEqual(sorted(b["id"] for b in body["batches"]), ["T102", "T103"])
        self.assertEqual(body["output_lots"], [])


if __name__ == "__main__":
    unittest.main()
