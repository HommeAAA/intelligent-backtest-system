from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .dsl_models import Condition, ConditionNode, LogicConfig, StrategyDSL
from .errors import CompileError
from .fallback_parser import infer_market


def _condition(left: str, operator: str, right):
    return ConditionNode(type="condition", condition=Condition(left=left, operator=operator, right=right))


def _group(operator: str, children: List[ConditionNode]):
    return ConditionNode(type="group", operator=operator, children=children)


@dataclass
class CompiledBacktestPlan:
    engine_params: Dict
    strategy_name: Optional[str]
    strategy_config: Dict
    strategy_instance: Optional[object]
    legacy_params: Dict


def legacy_params_to_dsl(params: Dict, query: str = "", warnings: Optional[List[str]] = None) -> StrategyDSL:
    warnings = warnings or []
    strategy = (params.get("strategy") or "MA").upper()
    indicator_params = params.get("indicatorParams") or {}

    instrument = {
        "symbol": params.get("symbol", "AAPL"),
        "market": infer_market(params.get("symbol", "AAPL")),
        "timeframe": "1d",
        "use_real_data": bool(params.get("useRealData", False)),
    }

    base = {
        "instrument": instrument,
        "window": {
            "start": params.get("startDate", "2023-01-01"),
            "end": params.get("endDate", "2024-01-01"),
        },
        "portfolio": {
            "initial_capital": float(params.get("initialCapital", 10000)),
            "position_mode": "LONG_ONLY",
            "position_sizing": "ALL_IN",
        },
        "risk": {
            "commission_rate": float(params.get("commissionRate", 0.001)),
            "slippage_rate": float(params.get("slippageRate", 0.001)),
        },
        "metadata": {
            "source": "legacy_fallback",
            "query": query,
        },
    }

    if strategy == "MA":
        fast = int(indicator_params.get("fastPeriod", 5))
        slow = int(indicator_params.get("slowPeriod", 20))
        base["strategy_template"] = "MA"
        base["indicators"] = {"ma": {"fast_period": fast, "slow_period": slow}}
        base["logic"] = {
            "entry": _condition("$ma.fast", "crosses_above", "$ma.slow").model_dump(),
            "exit": _condition("$ma.fast", "crosses_below", "$ma.slow").model_dump(),
        }
    elif strategy == "RSI":
        period = int(indicator_params.get("period", 14))
        oversold = float(indicator_params.get("oversold", 30))
        overbought = float(indicator_params.get("overbought", 70))
        base["strategy_template"] = "RSI"
        base["indicators"] = {"rsi": {"period": period, "oversold": oversold, "overbought": overbought}}
        base["logic"] = {
            "entry": _condition("$rsi.value", "crosses_below", oversold).model_dump(),
            "exit": _condition("$rsi.value", "crosses_above", overbought).model_dump(),
        }
    elif strategy == "BOLL":
        period = int(indicator_params.get("period", 20))
        std_dev = float(indicator_params.get("stdDev", 2))
        base["strategy_template"] = "BOLL"
        base["indicators"] = {"boll": {"period": period, "std_dev": std_dev}}
        base["logic"] = {
            "entry": _condition("$close", "<", "$boll.lower").model_dump(),
            "exit": _condition("$close", ">", "$boll.upper").model_dump(),
        }
    elif strategy == "MACD":
        fast = int(indicator_params.get("fastPeriod", 12))
        slow = int(indicator_params.get("slowPeriod", 26))
        signal = int(indicator_params.get("signalPeriod", 9))
        base["strategy_template"] = "MACD"
        base["indicators"] = {"macd": {"fast_period": fast, "slow_period": slow, "signal_period": signal}}
        base["logic"] = {
            "entry": _condition("$macd.line", "crosses_above", "$macd.signal").model_dump(),
            "exit": _condition("$macd.line", "crosses_below", "$macd.signal").model_dump(),
        }
    elif strategy == "KDJ":
        k_period = int(indicator_params.get("kPeriod", 9))
        d_period = int(indicator_params.get("dPeriod", 3))
        base["strategy_template"] = "KDJ"
        base["indicators"] = {"kdj": {"k_period": k_period, "d_period": d_period}}
        entry = _group(
            "AND",
            [
                _condition("$kdj.k", "crosses_above", "$kdj.d"),
                _condition("$kdj.k", "<", 20),
            ],
        )
        exit_node = _group(
            "AND",
            [
                _condition("$kdj.k", "crosses_below", "$kdj.d"),
                _condition("$kdj.k", ">", 80),
            ],
        )
        base["logic"] = {"entry": entry.model_dump(), "exit": exit_node.model_dump()}
    else:
        warnings.append(f"Unknown strategy '{strategy}', falling back to MA")
        base["strategy_template"] = "MA"
        base["indicators"] = {"ma": {"fast_period": 5, "slow_period": 20}}
        base["logic"] = {
            "entry": _condition("$ma.fast", "crosses_above", "$ma.slow").model_dump(),
            "exit": _condition("$ma.fast", "crosses_below", "$ma.slow").model_dump(),
        }

    return StrategyDSL.model_validate(base)


def dsl_to_legacy_params(dsl: StrategyDSL) -> Dict:
    indicator_params: Dict = {}
    strategy = dsl.strategy_template or "RULE"

    if strategy == "MA" and dsl.indicators.ma:
        indicator_params = {
            "fastPeriod": dsl.indicators.ma.fast_period,
            "slowPeriod": dsl.indicators.ma.slow_period,
        }
    elif strategy == "RSI" and dsl.indicators.rsi:
        indicator_params = {
            "period": dsl.indicators.rsi.period,
            "oversold": dsl.indicators.rsi.oversold,
            "overbought": dsl.indicators.rsi.overbought,
        }
    elif strategy == "BOLL" and dsl.indicators.boll:
        indicator_params = {
            "period": dsl.indicators.boll.period,
            "stdDev": dsl.indicators.boll.std_dev,
        }
    elif strategy == "MACD" and dsl.indicators.macd:
        indicator_params = {
            "fastPeriod": dsl.indicators.macd.fast_period,
            "slowPeriod": dsl.indicators.macd.slow_period,
            "signalPeriod": dsl.indicators.macd.signal_period,
        }
    elif strategy == "KDJ" and dsl.indicators.kdj:
        indicator_params = {
            "kPeriod": dsl.indicators.kdj.k_period,
            "dPeriod": dsl.indicators.kdj.d_period,
        }

    return {
        "symbol": dsl.instrument.symbol,
        "strategy": strategy,
        "startDate": dsl.window.start,
        "endDate": dsl.window.end,
        "initialCapital": int(dsl.portfolio.initial_capital),
        "indicatorParams": indicator_params,
        "useRealData": dsl.instrument.use_real_data,
        "commissionRate": dsl.risk.commission_rate,
        "slippageRate": dsl.risk.slippage_rate,
        "strategyDisplayName": strategy,
    }


def build_strategy_summary(dsl: StrategyDSL, warnings: Optional[List[str]] = None) -> str:
    warnings = warnings or []
    strategy_name = dsl.strategy_template or "RULE"
    parts = [
        f"symbol={dsl.instrument.symbol}",
        f"strategy={strategy_name}",
        f"window={dsl.window.start}->{dsl.window.end}",
        f"capital={dsl.portfolio.initial_capital:,.0f}",
        f"data={'real' if dsl.instrument.use_real_data else 'mock'}",
        f"commission={dsl.risk.commission_rate}",
        f"slippage={dsl.risk.slippage_rate}",
    ]
    if warnings:
        parts.append(f"warnings={len(warnings)}")
    return " | ".join(parts)


def compile_dsl(dsl: StrategyDSL) -> CompiledBacktestPlan:
    from strategies.rule import RuleStrategy

    strategy_instance = None
    strategy_name = dsl.strategy_template
    strategy_config: Dict = {}

    if strategy_name == "MA" and dsl.indicators.ma:
        strategy_config = {
            "fast_period": dsl.indicators.ma.fast_period,
            "slow_period": dsl.indicators.ma.slow_period,
        }
    elif strategy_name == "RSI" and dsl.indicators.rsi:
        strategy_config = {
            "period": dsl.indicators.rsi.period,
            "oversold": dsl.indicators.rsi.oversold,
            "overbought": dsl.indicators.rsi.overbought,
        }
    elif strategy_name == "BOLL" and dsl.indicators.boll:
        strategy_config = {
            "period": dsl.indicators.boll.period,
            "std_dev": dsl.indicators.boll.std_dev,
        }
    elif strategy_name == "MACD" and dsl.indicators.macd:
        strategy_config = {
            "fast_period": dsl.indicators.macd.fast_period,
            "slow_period": dsl.indicators.macd.slow_period,
            "signal_period": dsl.indicators.macd.signal_period,
        }
    elif strategy_name == "KDJ" and dsl.indicators.kdj:
        strategy_config = {
            "k_period": dsl.indicators.kdj.k_period,
            "d_period": dsl.indicators.kdj.d_period,
        }
    else:
        strategy_name = None
        strategy_config = {
            "name": "RULE",
            "indicators": dsl.indicators.model_dump(exclude_none=True),
            "entry": dsl.logic.entry.model_dump(),
            "exit": dsl.logic.exit.model_dump(),
            "stop_loss_pct": dsl.risk.stop_loss_pct,
            "take_profit_pct": dsl.risk.take_profit_pct,
        }
        strategy_instance = RuleStrategy(strategy_config)

    engine_params = {
        "symbol": dsl.instrument.symbol,
        "start_date": dsl.window.start,
        "end_date": dsl.window.end,
        "initial_capital": dsl.portfolio.initial_capital,
        "timeframe": dsl.instrument.timeframe,
        "use_real_data": dsl.instrument.use_real_data,
        "commission_rate": dsl.risk.commission_rate,
        "slippage_rate": dsl.risk.slippage_rate,
    }

    legacy_params = dsl_to_legacy_params(dsl)

    if strategy_name is None and strategy_instance is None:
        raise CompileError("Failed to compile DSL to executable strategy")

    return CompiledBacktestPlan(
        engine_params=engine_params,
        strategy_name=strategy_name,
        strategy_config=strategy_config,
        strategy_instance=strategy_instance,
        legacy_params=legacy_params,
    )


def empty_result_template(dsl: StrategyDSL) -> Dict:
    return {
        "symbol": dsl.instrument.symbol,
        "strategy": dsl.strategy_template or "RULE",
        "strategyDisplayName": dsl.strategy_template or "RULE",
        "params": {},
        "startDate": dsl.window.start,
        "endDate": dsl.window.end,
        "initialCapital": dsl.portfolio.initial_capital,
        "finalEquity": dsl.portfolio.initial_capital,
        "totalReturn": 0,
        "totalProfit": 0,
        "winRate": 0,
        "totalTrades": 0,
        "maxDrawdown": 0,
        "sharpeRatio": 0,
        "sortinoRatio": 0,
        "profitLossRatio": 0,
        "avgWin": 0,
        "avgLoss": 0,
        "commissionRate": dsl.risk.commission_rate,
        "slippageRate": dsl.risk.slippage_rate,
        "trades": [],
        "equityCurve": [],
        "priceData": [],
        "dataSource": "Real" if dsl.instrument.use_real_data else "Mock",
    }

