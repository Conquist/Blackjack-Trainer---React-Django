from django.test import TestCase


class ApiSmokeTests(TestCase):
    def test_health(self):
        r = self.client.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

    def test_default_rules(self):
        r = self.client.get("/api/game/rules/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["decks"], 6)
        self.assertEqual(r.json()["blackjack_payout"], "3:2")

    def test_pillar_status(self):
        for pillar in ("academy", "training", "progress"):
            self.assertEqual(self.client.get(f"/api/{pillar}/").status_code, 200)

    def test_cors_header_for_vite(self):
        r = self.client.get("/api/health/", HTTP_ORIGIN="http://localhost:5173")
        self.assertEqual(r["Access-Control-Allow-Origin"], "http://localhost:5173")
