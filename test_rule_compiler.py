import unittest

from nlp.compiler import compile_dsl
from nlp.dsl_models import StrategyDSL
from strategies.rule import RuleStrategy


class TestRuleCompiler(unittest.TestCase):
    def test_compile_rule_strategy(self):
        dsl = StrategyDSL.model_validate(
            {
                "version": "1.0",
                "instrument": {
                    "symbol": "AAPL",
                    "market": "US",
                    "timeframe": "1d",
                    "use_real_data": False,
                },
                "window": {"start": "2023-01-01", "end": "2023-04-01"},
                "portfolio": {
                    "initial_capital": 100000,
                    "position_mode": "LONG_ONLY",
                    "position_sizing": "ALL_IN",
                },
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
        )

        compiled = compile_dsl(dsl)
        self.assertIsNone(compiled.strategy_name)
        self.assertIsInstance(compiled.strategy_instance, RuleStrategy)
        self.assertEqual(compiled.engine_params["symbol"], "AAPL")


if __name__ == "__main__":
    unittest.main()

