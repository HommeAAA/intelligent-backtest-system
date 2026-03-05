from __future__ import annotations

import re
from datetime import datetime
from typing import List, Tuple

from .dsl_models import ConditionNode, StrategyDSL
from .errors import DSLValidationError

_REFERENCE_PATTERN = re.compile(r"^\$([a-zA-Z_][a-zA-Z0-9_\.]*)(?:_prev)?$")


def _extract_condition_nodes(node: ConditionNode) -> List:
    if node.type == "condition":
        return [node.condition]
    conditions = []
    for child in node.children:
        conditions.extend(_extract_condition_nodes(child))
    return conditions


def _required_indicator_from_ref(reference: str):
    if not reference.startswith("$"):
        return None
    normalized = reference[1:]
    if normalized.endswith("_prev"):
        normalized = normalized[: -len("_prev")]

    if normalized.startswith(("open", "high", "low", "close", "volume", "price")):
        return None
    if normalized.startswith("ma"):
        return "ma"
    if normalized.startswith("rsi"):
        return "rsi"
    if normalized.startswith("boll"):
        return "boll"
    if normalized.startswith("macd"):
        return "macd"
    if normalized.startswith("kdj"):
        return "kdj"
    return "unknown"


def validate_dsl_semantics(dsl: StrategyDSL) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    try:
        start = datetime.strptime(dsl.window.start, "%Y-%m-%d")
        end = datetime.strptime(dsl.window.end, "%Y-%m-%d")
        if start >= end:
            errors.append("window.start must be earlier than window.end")
    except ValueError:
        errors.append("window date format must be YYYY-MM-DD")

    if dsl.portfolio.position_mode != "LONG_ONLY":
        errors.append("V1 only supports LONG_ONLY position mode")

    conditions = _extract_condition_nodes(dsl.logic.entry) + _extract_condition_nodes(dsl.logic.exit)
    required_indicators = set()

    for condition in conditions:
        left = condition.left
        if not _REFERENCE_PATTERN.match(left):
            errors.append(f"Invalid condition left operand: {left}")

        if isinstance(condition.right, str) and condition.right.startswith("$"):
            if not _REFERENCE_PATTERN.match(condition.right):
                errors.append(f"Invalid condition right operand: {condition.right}")

        left_indicator = _required_indicator_from_ref(left)
        right_indicator = _required_indicator_from_ref(condition.right) if isinstance(condition.right, str) else None

        for indicator in (left_indicator, right_indicator):
            if indicator and indicator != "unknown":
                required_indicators.add(indicator)
            if indicator == "unknown":
                errors.append(f"Unknown indicator reference: {left if indicator == left_indicator else condition.right}")

    for indicator in required_indicators:
        if getattr(dsl.indicators, indicator) is None:
            errors.append(f"Condition references indicator '{indicator}' but indicators.{indicator} is missing")

    if dsl.instrument.timeframe != "1d":
        warnings.append("V1 execution is optimized for 1d bars; other timeframes may be approximated")

    if not dsl.instrument.use_real_data:
        warnings.append("Using simulated data unless use_real_data=true")

    if dsl.risk.stop_loss_pct is None and dsl.risk.take_profit_pct is None:
        warnings.append("No stop-loss / take-profit configured")

    if errors:
        raise DSLValidationError("DSL semantic validation failed", details={"errors": errors})

    return warnings, errors

