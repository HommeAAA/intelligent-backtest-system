import glob
import os
import unittest

from app import app
from integration import BacktestAdapter
from nlp.compiler import legacy_params_to_dsl
from nlp.llm_parser import NaturalLanguageDSLParser


class BaseApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True

    def setUp(self):
        self.client = app.test_client()


class ParsingLayerTests(BaseApiTest):
    def test_query_produces_valid_preview(self):
        response = self.client.post(
            "/api/backtest",
            json={"query": "backtest apple with ma from 2023-01-01 to 2023-06-01 initial capital 100000"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()

        self.assertTrue(payload["success"])
        self.assertEqual(payload["mode"], "preview")
        self.assertTrue(payload["requiresConfirmation"])
        self.assertIn("confirmation_token", payload)
        self.assertIn("dsl", payload)
        self.assertIn("warnings", payload)

    def test_ambiguous_query_requires_confirmation(self):
        response = self.client.post("/api/backtest", json={"query": "backtest apple"})
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()

        self.assertTrue(payload["success"])
        self.assertTrue(payload["requiresConfirmation"])
        self.assertGreaterEqual(len(payload["warnings"]), 1)

    def test_parser_fallback_without_llm(self):
        old_openai = os.environ.get("OPENAI_API_KEY")
        old_local = os.environ.get("LOCAL_LLM_URL")
        os.environ["OPENAI_API_KEY"] = ""
        os.environ["LOCAL_LLM_URL"] = ""
        try:
            parser = NaturalLanguageDSLParser()
            output = parser.parse("backtest AAPL MA from 2023-01-01 to 2023-03-01 capital 100000")
            self.assertTrue(output.trace.fallback_used)
            self.assertEqual(output.trace.provider, "fallback")
        finally:
            if old_openai is None:
                os.environ.pop("OPENAI_API_KEY", None)
            else:
                os.environ["OPENAI_API_KEY"] = old_openai
            if old_local is None:
                os.environ.pop("LOCAL_LLM_URL", None)
            else:
                os.environ["LOCAL_LLM_URL"] = old_local


class DslCompileTests(BaseApiTest):
    def test_invalid_dsl_returns_validation_error(self):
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
                    "condition": {"left": "$ma.fast", "operator": "BAD_OP", "right": "$ma.slow"},
                },
                "exit": {
                    "type": "condition",
                    "condition": {"left": "$ma.fast", "operator": "crosses_below", "right": "$ma.slow"},
                },
            },
            "strategy_template": "MA",
        }

        response = self.client.post("/api/backtest-with-params", json={"params": {"dsl": dsl}})
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertEqual(payload["errorCode"], "DSL_VALIDATION_ERROR")

    def test_rule_dsl_runs(self):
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
                    "condition": {"left": "$close", "operator": ">", "right": "$ma.fast"},
                },
                "exit": {
                    "type": "condition",
                    "condition": {"left": "$close", "operator": "<", "right": "$ma.fast"},
                },
            },
        }

        response = self.client.post("/api/backtest-with-params", json={"params": {"dsl": dsl}})
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["result"]["symbol"], "AAPL")

    def test_ma_template_consistency_with_legacy(self):
        adapter = BacktestAdapter()
        legacy_params = {
            "symbol": "AAPL",
            "strategy": "MA",
            "startDate": "2023-01-01",
            "endDate": "2023-06-01",
            "initialCapital": 100000,
            "indicatorParams": {"fastPeriod": 5, "slowPeriod": 20},
            "useRealData": False,
            "commissionRate": 0.001,
            "slippageRate": 0.001,
        }
        dsl = legacy_params_to_dsl(legacy_params, query="")

        r1 = adapter.run_backtest(legacy_params, query="legacy")
        from nlp.compiler import compile_dsl

        compiled = compile_dsl(dsl)
        r2 = adapter.run_compiled_backtest(compiled, query="dsl")

        self.assertEqual(r1["symbol"], r2["symbol"])
        self.assertAlmostEqual(r1["totalReturn"], r2["totalReturn"], places=6)
        self.assertEqual(r1["totalTrades"], r2["totalTrades"])


class ApiRegressionTests(BaseApiTest):
    def test_preview_contract_contains_legacy_parsed_shape(self):
        response = self.client.post(
            "/api/backtest",
            json={"query": "backtest AAPL MA from 2023-01-01 to 2023-06-01 capital 100000"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("parsed", payload)
        self.assertIn("symbol", payload["parsed"])
        self.assertIn("strategy", payload["parsed"])
        self.assertIn("result", payload)


    def test_corrupt_history_file_does_not_break_confirm(self):
        with open("backtest_history.json", "w", encoding="utf-8") as handle:
            handle.write('{"broken": true')

        preview = self.client.post(
            "/api/backtest",
            json={"query": "backtest AAPL MA from 2023-01-01 to 2023-03-01 capital 100000"},
        )
        self.assertEqual(preview.status_code, 200)
        token = preview.get_json()["confirmation_token"]

        confirm = self.client.post("/api/backtest/confirm", json={"confirmation_token": token})
        self.assertEqual(confirm.status_code, 200)
        self.assertTrue(confirm.get_json()["success"])

        backups = glob.glob("backtest_history.json.corrupt.*")
        self.assertGreaterEqual(len(backups), 1)

    def test_confirm_requires_token(self):
        response = self.client.post("/api/backtest/confirm", json={})
        self.assertEqual(response.status_code, 400)
        payload = response.get_json()
        self.assertFalse(payload["success"])


class EndToEndTests(BaseApiTest):
    def test_full_chain_multi_asset(self):
        self.client.post("/api/history/clear", json={})

        cases = [
            ("backtest AAPL MA from 2023-01-01 to 2023-03-01 capital 100000", "AAPL"),
            ("backtest gold MA from 2023-01-01 to 2023-03-01 capital 100000", "GC=F"),
            ("backtest btc MA from 2023-01-01 to 2023-03-01 capital 100000", "BTC-USD"),
            ("backtest hs300 MA from 2023-01-01 to 2023-03-01 capital 100000", "000300.SS"),
        ]

        for query, expected_symbol in cases:
            preview = self.client.post("/api/backtest", json={"query": query})
            self.assertEqual(preview.status_code, 200)
            preview_payload = preview.get_json()
            self.assertTrue(preview_payload["success"])
            token = preview_payload["confirmation_token"]

            confirm = self.client.post("/api/backtest/confirm", json={"confirmation_token": token})
            self.assertEqual(confirm.status_code, 200)
            confirm_payload = confirm.get_json()
            self.assertTrue(confirm_payload["success"])
            self.assertEqual(confirm_payload["result"]["symbol"], expected_symbol)

        history = self.client.get("/api/history")
        self.assertEqual(history.status_code, 200)
        history_payload = history.get_json()
        self.assertTrue(history_payload["success"])
        self.assertGreaterEqual(len(history_payload["history"]), 4)


if __name__ == "__main__":
    unittest.main()


