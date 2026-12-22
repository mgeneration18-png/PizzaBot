import os
import unittest
from unittest.mock import patch

os.environ.setdefault("BOT_TOKEN", "123456:TEST_ONLY_NOT_A_REAL_TOKEN")
os.environ.setdefault("ADMIN_ID", "0")

from fastapi.testclient import TestClient
from app.api import app as api_module


class TelegramWebhookTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api_module.app)
        self.previous_secret = api_module.TELEGRAM_WEBHOOK_SECRET

    def tearDown(self):
        api_module.TELEGRAM_WEBHOOK_SECRET = self.previous_secret
        self.client.close()

    def test_webhook_rejects_missing_configuration(self):
        api_module.TELEGRAM_WEBHOOK_SECRET = ""
        response = self.client.post("/telegram/webhook", json={"update_id": 1})
        self.assertEqual(response.status_code, 503)

    def test_webhook_rejects_invalid_secret(self):
        api_module.TELEGRAM_WEBHOOK_SECRET = "a" * 40
        response = self.client.post(
            "/telegram/webhook",
            json={"update_id": 1},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
        )
        self.assertEqual(response.status_code, 403)

    def test_health_route_is_registered(self):
        route_paths = {route.path for route in api_module.app.routes}
        self.assertIn("/healthz", route_paths)

    def test_vercel_entrypoint_exports_fastapi_app(self):
        from api.index import app
        self.assertIs(app, api_module.app)


if __name__ == "__main__":
    unittest.main()
