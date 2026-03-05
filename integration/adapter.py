"""Integration adapter between legacy parameter format and the new backtest core."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional

from core import BacktestEngine, SimpleExecutor
from data import MockDataAdapter, YFinanceAdapter
from strategies import (
    BollingerBandsStrategy,
    KDJStrategy,
    MACDStrategy,
    MAStrategy,
    RSIStrategy,
)


class BacktestAdapter:
    def __init__(self):
        self.strategy_map = {
            "MA": MAStrategy,
            "RSI": RSIStrategy,
            "BOLL": BollingerBandsStrategy,
            "MACD": MACDStrategy,
            "KDJ": KDJStrategy,
        }

        self.symbol_prices = {
            "AAPL": 150.0,
            "MSFT": 300.0,
            "GOOGL": 140.0,
            "AMZN": 150.0,
            "TSLA": 250.0,
            "META": 350.0,
            "NVDA": 450.0,
            "BABA": 80.0,
            "JD": 30.0,
            "PDD": 100.0,
            "BIDU": 110.0,
            "NTES": 90.0,
            "PTR": 50.0,
            "SNP": 45.0,
            "GC=F": 2000.0,
            "SI=F": 24.0,
            "CL=F": 75.0,
            "BTC-USD": 40000.0,
            "ETH-USD": 2200.0,
            "600519.SS": 1700.0,
            "600036.SS": 35.0,
            "300750.SZ": 200.0,
            "002594.SZ": 250.0,
            "000300.SS": 4000.0,
            "^GSPC": 4500.0,
            "^IXIC": 14000.0,
            "^DJI": 35000.0,
        }

    def _get_initial_price(self, symbol: str) -> float:
        return self.symbol_prices.get(symbol, 100.0)

    def _convert_strategy_params(self, strategy_name: str, indicator_params: Dict) -> Dict:
        if strategy_name == "MA":
            return {
                "fast_period": indicator_params.get("fastPeriod", 5),
                "slow_period": indicator_params.get("slowPeriod", 20),
            }
        if strategy_name == "RSI":
            return {
                "period": indicator_params.get("period", 14),
                "oversold": indicator_params.get("oversold", 30),
                "overbought": indicator_params.get("overbought", 70),
            }
        if strategy_name == "BOLL":
            return {
                "period": indicator_params.get("period", 20),
                "std_dev": indicator_params.get("stdDev", 2),
            }
        if strategy_name == "MACD":
            return {
                "fast_period": indicator_params.get("fastPeriod", 12),
                "slow_period": indicator_params.get("slowPeriod", 26),
                "signal_period": indicator_params.get("signalPeriod", 9),
            }
        if strategy_name == "KDJ":
            return {
                "k_period": indicator_params.get("kPeriod", 9),
                "d_period": indicator_params.get("dPeriod", 3),
            }
        return {"fast_period": 5, "slow_period": 20}

    def convert_params(self, old_params: Dict) -> Dict:
        strategy_name = old_params.get("strategy", "MA")
        indicator_params = old_params.get("indicatorParams", {})

        return {
            "symbol": old_params.get("symbol", "AAPL"),
            "start_date": old_params.get("startDate", "2023-01-01"),
            "end_date": old_params.get("endDate", "2024-01-01"),
            "initial_capital": old_params.get("initialCapital", 10000),
            "timeframe": "1d",
            "strategy_name": strategy_name,
            "strategy_config": self._convert_strategy_params(strategy_name, indicator_params),
            "use_real_data": old_params.get("useRealData", False),
            "commission_rate": old_params.get("commissionRate", 0.001),
            "slippage_rate": old_params.get("slippageRate", 0.001),
        }

    def run_backtest(self, params: Dict, query: str = "") -> Dict:
        if "strategy" in params:
            new_params = self.convert_params(params)
            original_params = params
        else:
            new_params = params
            original_params = {
                "symbol": new_params.get("symbol", "AAPL"),
                "strategy": new_params.get("strategy_name", "MA"),
                "startDate": new_params.get("start_date", "2023-01-01"),
                "endDate": new_params.get("end_date", "2024-01-01"),
                "initialCapital": new_params.get("initial_capital", 10000),
                "indicatorParams": {},
                "useRealData": new_params.get("use_real_data", False),
                "commissionRate": new_params.get("commission_rate", 0.001),
                "slippageRate": new_params.get("slippage_rate", 0.001),
            }

        return self._run_engine(
            new_params=new_params,
            original_params=original_params,
            query=query,
            strategy_instance=None,
        )

    def run_compiled_backtest(self, compiled_plan, query: str = "") -> Dict:
        return self._run_engine(
            new_params=compiled_plan.engine_params,
            original_params=compiled_plan.legacy_params,
            query=query,
            strategy_instance=compiled_plan.strategy_instance,
            strategy_name=compiled_plan.strategy_name,
            strategy_config=compiled_plan.strategy_config,
        )

    def _run_engine(
        self,
        *,
        new_params: Dict,
        original_params: Dict,
        query: str,
        strategy_instance=None,
        strategy_name: Optional[str] = None,
        strategy_config: Optional[Dict] = None,
    ) -> Dict:
        engine_config = {
            "symbol": new_params["symbol"],
            "start_date": new_params["start_date"],
            "end_date": new_params["end_date"],
            "initial_capital": new_params["initial_capital"],
            "timeframe": new_params.get("timeframe", "1d"),
        }

        engine = BacktestEngine(engine_config)

        if new_params.get("use_real_data", False):
            engine.set_data_adapter(YFinanceAdapter())
        else:
            initial_price = self._get_initial_price(new_params["symbol"])
            engine.set_data_adapter(MockDataAdapter(seed=42, initial_price=initial_price))

        if strategy_instance is not None:
            engine.set_strategy(strategy_instance)
        else:
            name = strategy_name or new_params.get("strategy_name", "MA")
            cfg = strategy_config or new_params.get("strategy_config", {})
            strategy_class = self.strategy_map.get(name, MAStrategy)
            engine.set_strategy(strategy_class(cfg))

        executor_config = {
            "commission_rate": new_params.get("commission_rate", 0.001),
            "slippage_rate": new_params.get("slippage_rate", 0.001),
        }
        engine.set_executor(SimpleExecutor(executor_config))

        result = engine.run()
        return self._convert_result_to_old_format(result, original_params, query)

    def _convert_result_to_old_format(self, result, original_params: Dict, query: str) -> Dict:
        trades = []
        for trade in result.trades:
            trades.append(
                {
                    "date": trade.entry_time.strftime("%Y-%m-%d") if trade.entry_time else None,
                    "type": "BUY",
                    "price": trade.entry_price,
                    "shares": trade.shares,
                    "value": (trade.entry_price or 0) * trade.shares,
                    "commission": trade.entry_order.commission if trade.entry_order else 0,
                }
            )
            if not trade.is_open and trade.exit_order:
                trades.append(
                    {
                        "date": trade.exit_time.strftime("%Y-%m-%d") if trade.exit_time else None,
                        "type": "SELL",
                        "price": trade.exit_price,
                        "shares": trade.shares,
                        "value": (trade.exit_price or 0) * trade.shares,
                        "commission": trade.exit_order.commission,
                        "profit": trade.pnl,
                    }
                )

        equity_curve = [
            {
                "date": point["date"].strftime("%Y-%m-%d") if isinstance(point["date"], datetime) else point["date"],
                "equity": point["equity"],
            }
            for point in result.equity_curve
        ]

        price_data = [
            {
                "date": bar.timestamp.strftime("%Y-%m-%d"),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
            for bar in result.bars
        ]

        closed = [t for t in result.trades if not t.is_open]
        wins = [t.pnl for t in closed if t.pnl > 0]
        losses = [abs(t.pnl) for t in closed if t.pnl < 0]
        avg_win = sum(wins) / len(wins) if wins else 0
        avg_loss = sum(losses) / len(losses) if losses else 0
        pl_ratio = avg_win / avg_loss if avg_loss else (float("inf") if avg_win > 0 else 0)

        return {
            "symbol": result.symbol,
            "strategy": result.strategy_name,
            "strategyDisplayName": original_params.get("strategyDisplayName", result.strategy_name),
            "params": original_params.get("indicatorParams", {}),
            "startDate": result.start_date,
            "endDate": result.end_date,
            "initialCapital": result.initial_capital,
            "finalEquity": result.final_equity,
            "totalReturn": result.total_return,
            "totalProfit": result.final_equity - result.initial_capital,
            "winRate": result.win_rate,
            "totalTrades": result.total_trades,
            "maxDrawdown": result.max_drawdown,
            "sharpeRatio": result.sharpe_ratio,
            "sortinoRatio": 0,
            "profitLossRatio": round(pl_ratio, 2) if pl_ratio != float("inf") else "inf",
            "avgWin": round(avg_win, 2),
            "avgLoss": round(avg_loss, 2),
            "commissionRate": original_params.get("commissionRate", 0.001),
            "slippageRate": original_params.get("slippageRate", 0.001),
            "trades": trades,
            "equityCurve": equity_curve,
            "priceData": price_data,
            "dataSource": "Real" if original_params.get("useRealData", False) else "Mock",
            "query": query,
        }


def run_backtest_with_new_arch(params: Dict, query: str = "") -> Dict:
    adapter = BacktestAdapter()
    return adapter.run_backtest(params, query)

