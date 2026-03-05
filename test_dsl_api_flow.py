import unittest

from app import app


class TestBacktestApiFlow(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_preview_then_confirm(self):
        preview = self.client.post(
            "/api/backtest",
            json={"query": "backtest AAPL with MA strategy from 2023-01-01 to 2023-06-01 capital 100000"},
        )
        self.assertEqual(preview.status_code, 200)
        preview_json = preview.get_json()

        self.assertTrue(preview_json["success"])
        self.assertEqual(preview_json["mode"], "preview")
        self.assertTrue(preview_json["requiresConfirmation"])
        self.assertIn("confirmation_token", preview_json)
        self.assertIn("dsl", preview_json)

        confirm = self.client.post(
            "/api/backtest/confirm",
            json={"confirmation_token": preview_json["confirmation_token"]},
        )
        self.assertEqual(confirm.status_code, 200)
        confirm_json = confirm.get_json()

        self.assertTrue(confirm_json["success"])
        self.assertEqual(confirm_json["mode"], "executed")
        self.assertIn("result", confirm_json)
        self.assertIn("finalEquity", confirm_json["result"])

    def test_invalid_confirmation_token(self):
        response = self.client.post("/api/backtest/confirm", json={"confirmation_token": "invalid"})
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertFalse(payload["success"])
        self.assertEqual(payload["errorCode"], "BACKTEST_ERROR")

    def test_backtest_with_dsl_direct(self):
        dsl = {
            "version": "1.0",
            "instrument": {"symbol": "AAPL", "market": "US", "timeframe": "1d", "use_real_data": False},
            "window": {"start": "2023-01-01", "end": "2023-06-01"},
            "portfolio": {"initial_capital": 100000, "position_mode": "LONG_ONLY", "position_sizing": "ALL_IN"},
            "risk": {"commission_rate": 0.001, "slippage_rate": 0.001},
            "indicators": {"ma": {"fast_period": 5, "slow_period": 20}},
            "logic": {
                "entry": {
                    "type": "condition",
                    "condition": {"left": "$ma.fast", "operator": "crosses_above", "right": "$ma.slow"},
                },
                "exit": {
                    "type": "condition",
                    "condition": {"left": "$ma.fast", "operator": "crosses_below", "right": "$ma.slow"},
                },
            },
            "strategy_template": "MA",
        }

        response = self.client.post(
            "/api/backtest-with-params",
            json={"params": {"dsl": dsl}},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()

        self.assertTrue(payload["success"])
        self.assertEqual(payload["mode"], "executed")
        self.assertIn("result", payload)
        self.assertEqual(payload["result"]["symbol"], "AAPL")


if __name__ == "__main__":
    unittest.main()

