from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from core.indicators import Indicator
from core.models import Bar, Signal, SignalType
from strategies.base import Strategy


class RuleStrategy(Strategy):
    """Interprets a validated DSL rule tree and emits BUY/SELL/HOLD signals."""

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config or {})
        self.name = self.config.get("name", "RULE")
        self.indicator_config = self.config.get("indicators", {})
        self.entry_node = self.config.get("entry", {})
        self.exit_node = self.config.get("exit", {})
        self.stop_loss_pct = self.config.get("stop_loss_pct")
        self.take_profit_pct = self.config.get("take_profit_pct")

        self._indicator_cache: Dict[str, List[Optional[float]]] = {}
        self._in_position = False
        self._entry_price: Optional[float] = None

    def set_data(self, bars: List[Bar]):
        super().set_data(bars)
        self._compute_indicator_cache(bars)
        self._in_position = False
        self._entry_price = None

    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        bar = bars[current_index]
        current_price = bar.close

        if current_index < self.warmup_period():
            return Signal(
                type=SignalType.HOLD,
                timestamp=bar.timestamp,
                price=current_price,
                strategy_name=self.name,
            )

        # Risk exits have priority.
        if self._in_position and self._entry_price and self._entry_price > 0:
            pnl_pct = (current_price - self._entry_price) / self._entry_price
            if self.stop_loss_pct and pnl_pct <= -abs(float(self.stop_loss_pct)):
                self._in_position = False
                self._entry_price = None
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bar.timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={"reason": "stop_loss", "pnl_pct": pnl_pct},
                )
            if self.take_profit_pct and pnl_pct >= abs(float(self.take_profit_pct)):
                self._in_position = False
                self._entry_price = None
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bar.timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={"reason": "take_profit", "pnl_pct": pnl_pct},
                )

        should_entry = self._evaluate_node(self.entry_node, bars, current_index)
        should_exit = self._evaluate_node(self.exit_node, bars, current_index)

        if not self._in_position and should_entry:
            self._in_position = True
            self._entry_price = current_price
            return Signal(
                type=SignalType.BUY,
                timestamp=bar.timestamp,
                price=current_price,
                strength=1.0,
                strategy_name=self.name,
                metadata={"reason": "entry_rule"},
            )

        if self._in_position and should_exit:
            self._in_position = False
            self._entry_price = None
            return Signal(
                type=SignalType.SELL,
                timestamp=bar.timestamp,
                price=current_price,
                strength=1.0,
                strategy_name=self.name,
                metadata={"reason": "exit_rule"},
            )

        return Signal(
            type=SignalType.HOLD,
            timestamp=bar.timestamp,
            price=current_price,
            strategy_name=self.name,
        )

    def warmup_period(self) -> int:
        periods = [1]

        ma_cfg = self.indicator_config.get("ma")
        if ma_cfg:
            periods.append(int(ma_cfg.get("slow_period", 20)))

        rsi_cfg = self.indicator_config.get("rsi")
        if rsi_cfg:
            periods.append(int(rsi_cfg.get("period", 14)) + 1)

        boll_cfg = self.indicator_config.get("boll")
        if boll_cfg:
            periods.append(int(boll_cfg.get("period", 20)))

        macd_cfg = self.indicator_config.get("macd")
        if macd_cfg:
            periods.append(int(macd_cfg.get("slow_period", 26)) + int(macd_cfg.get("signal_period", 9)))

        kdj_cfg = self.indicator_config.get("kdj")
        if kdj_cfg:
            periods.append(int(kdj_cfg.get("k_period", 9)))

        return max(periods)

    def _compute_indicator_cache(self, bars: List[Bar]):
        closes = [bar.close for bar in bars]
        highs = [bar.high for bar in bars]
        lows = [bar.low for bar in bars]

        ma_cfg = self.indicator_config.get("ma")
        if ma_cfg:
            fast = int(ma_cfg.get("fast_period", 5))
            slow = int(ma_cfg.get("slow_period", 20))
            self._indicator_cache["ma.fast"] = Indicator.sma(closes, fast)
            self._indicator_cache["ma.slow"] = Indicator.sma(closes, slow)

        rsi_cfg = self.indicator_config.get("rsi")
        if rsi_cfg:
            period = int(rsi_cfg.get("period", 14))
            self._indicator_cache["rsi.value"] = Indicator.rsi(closes, period)

        boll_cfg = self.indicator_config.get("boll")
        if boll_cfg:
            period = int(boll_cfg.get("period", 20))
            std_dev = float(boll_cfg.get("std_dev", 2.0))
            middle, upper, lower = Indicator.bollinger_bands(closes, period, std_dev)
            self._indicator_cache["boll.middle"] = middle
            self._indicator_cache["boll.upper"] = upper
            self._indicator_cache["boll.lower"] = lower

        macd_cfg = self.indicator_config.get("macd")
        if macd_cfg:
            fast = int(macd_cfg.get("fast_period", 12))
            slow = int(macd_cfg.get("slow_period", 26))
            signal = int(macd_cfg.get("signal_period", 9))
            line, signal_line, hist = Indicator.macd(closes, fast, slow, signal)
            self._indicator_cache["macd.line"] = line
            self._indicator_cache["macd.signal"] = signal_line
            self._indicator_cache["macd.hist"] = hist

        kdj_cfg = self.indicator_config.get("kdj")
        if kdj_cfg:
            k_period = int(kdj_cfg.get("k_period", 9))
            d_period = int(kdj_cfg.get("d_period", 3))
            k, d, j = Indicator.kdj(highs, lows, closes, k_period, d_period)
            self._indicator_cache["kdj.k"] = k
            self._indicator_cache["kdj.d"] = d
            self._indicator_cache["kdj.j"] = j

    def _evaluate_node(self, node: Dict[str, Any], bars: List[Bar], index: int) -> bool:
        node_type = node.get("type")
        if node_type == "condition":
            return self._evaluate_condition(node.get("condition", {}), bars, index)

        operator = node.get("operator")
        children = node.get("children", [])
        if not children:
            return False

        if operator == "AND":
            return all(self._evaluate_node(child, bars, index) for child in children)
        if operator == "OR":
            return any(self._evaluate_node(child, bars, index) for child in children)
        if operator == "NOT":
            return not self._evaluate_node(children[0], bars, index)

        return False

    def _evaluate_condition(self, condition: Dict[str, Any], bars: List[Bar], index: int) -> bool:
        left = condition.get("left")
        operator = condition.get("operator")
        right = condition.get("right")

        left_now, left_prev = self._resolve_operand(left, bars, index)
        right_now, right_prev = self._resolve_operand(right, bars, index)

        if operator in {">", ">=", "<", "<=", "==", "!="}:
            if left_now is None or right_now is None:
                return False
            return self._compare(left_now, right_now, operator)

        if operator == "crosses_above":
            if None in (left_now, left_prev, right_now, right_prev):
                return False
            return left_prev <= right_prev and left_now > right_now

        if operator == "crosses_below":
            if None in (left_now, left_prev, right_now, right_prev):
                return False
            return left_prev >= right_prev and left_now < right_now

        return False

    @staticmethod
    def _compare(left: float, right: float, operator: str) -> bool:
        if operator == ">":
            return left > right
        if operator == ">=":
            return left >= right
        if operator == "<":
            return left < right
        if operator == "<=":
            return left <= right
        if operator == "==":
            return left == right
        if operator == "!=":
            return left != right
        return False

    def _resolve_operand(self, operand: Any, bars: List[Bar], index: int) -> Tuple[Optional[float], Optional[float]]:
        if isinstance(operand, (int, float)):
            value = float(operand)
            return value, value

        if isinstance(operand, bool):
            value = 1.0 if operand else 0.0
            return value, value

        if not isinstance(operand, str):
            return None, None

        if not operand.startswith("$"):
            try:
                value = float(operand)
                return value, value
            except ValueError:
                return None, None

        ref = operand[1:]
        explicit_prev = ref.endswith("_prev") or ref.endswith(".prev")
        if explicit_prev:
            if ref.endswith("_prev"):
                ref = ref[: -len("_prev")]
            else:
                ref = ref[: -len(".prev")]

        current = self._resolve_reference_value(ref, bars, index)
        previous = self._resolve_reference_value(ref, bars, index - 1) if index > 0 else None

        if explicit_prev:
            return previous, self._resolve_reference_value(ref, bars, index - 2) if index > 1 else None

        return current, previous

    def _resolve_reference_value(self, ref: str, bars: List[Bar], index: int) -> Optional[float]:
        if index < 0 or index >= len(bars):
            return None

        bar = bars[index]
        if ref in {"open", "price.open"}:
            return float(bar.open)
        if ref in {"high", "price.high"}:
            return float(bar.high)
        if ref in {"low", "price.low"}:
            return float(bar.low)
        if ref in {"close", "price.close", "price"}:
            return float(bar.close)
        if ref in {"volume", "price.volume"}:
            return float(bar.volume)

        cache = self._indicator_cache.get(ref)
        if cache is None:
            return None
        value = cache[index]
        return float(value) if value is not None else None

