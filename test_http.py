import base64
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient


class PublicDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = patch.dict(os.environ, {
            "DB_PATH": str(Path(cls.tmp.name) / "triage.db"),
            "PUBLIC_DEMO": "1",
            "DEMO_USER": "demo",
            "DEMO_PASSWORD": "test-password",
            "DEMO_ORIGIN": "https://triage-demo.knailab.com",
        })
        cls.env.start()
        cls.module = importlib.import_module("app")
        cls.client = TestClient(cls.module.app)
        cls.auth = "Basic " + base64.b64encode(b"demo:test-password").decode()

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.env.stop()
        cls.tmp.cleanup()

    def test_authentication_and_origin(self):
        self.assertEqual(self.client.get("/api/jobs").status_code, 401)
        self.assertEqual(self.client.get("/api/jobs", headers={"Authorization": self.auth}).status_code, 200)
        payload = {"event_id": "http-1", "source": "form", "email": "buyer@example.com", "message": "Pricing request"}
        bad = self.client.post("/api/inquiries", json=payload, headers={"Authorization": self.auth, "Origin": "https://other.example"})
        self.assertEqual(bad.status_code, 403)
        good = self.client.post("/api/inquiries", json=payload, headers={"Authorization": self.auth, "Origin": "https://triage-demo.knailab.com"})
        self.assertEqual(good.status_code, 202)

    def test_rate_limit(self):
        self.module._hits.clear()
        with patch.dict(os.environ, {"DEMO_RATE_LIMIT": "1"}):
            self.assertEqual(self.client.get("/health", headers={"Authorization": self.auth}).status_code, 200)
            self.assertEqual(self.client.get("/health", headers={"Authorization": self.auth}).status_code, 429)
        self.module._hits.clear()


if __name__ == "__main__":
    unittest.main()
