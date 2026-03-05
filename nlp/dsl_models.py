from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator


AllowedTimeframe = Literal["1d", "1wk", "1mo"]
AllowedMarket = Literal["US", "CN", "HK", "FUTURES", "CRYPTO", "INDEX", "UNKNOWN"]
NodeType = Literal["group", "condition"]
GroupOperator = Literal["AND", "OR", "NOT"]
ComparisonOperator = Literal[
    ">",
    ">=",
    "<",
    "<=",
    "==",
    "!=",
    "crosses_above",
    "crosses_below",
]


class InstrumentConfig(BaseModel):
    symbol: str = Field(..., min_length=1)
    market: AllowedMarket = "UNKNOWN"
    timeframe: AllowedTimeframe = "1d"
    use_real_data: bool = False


class WindowConfig(BaseModel):
    start: str
    end: str

    @field_validator("start", "end")
    @classmethod
    def validate_date(cls, value: str) -> str:
        datetime.strptime(value, "%Y-%m-%d")
        return value

    @model_validator(mode="after")
    def validate_range(self) -> "WindowConfig":
        if self.start >= self.end:
            raise ValueError("window.start must be earlier than window.end")
        return self


class PortfolioConfig(BaseModel):
    initial_capital: float = Field(default=10000, gt=0)
    position_mode: Literal["LONG_ONLY"] = "LONG_ONLY"
    position_sizing: Literal["ALL_IN", "FIXED_SHARES"] = "ALL_IN"
    fixed_shares: Optional[int] = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validate_sizing(self) -> "PortfolioConfig":
        if self.position_sizing == "FIXED_SHARES" and not self.fixed_shares:
            raise ValueError("fixed_shares is required when position_sizing=FIXED_SHARES")
        return self


class RiskConfig(BaseModel):
    commission_rate: float = Field(default=0.001, ge=0, le=0.1)
    slippage_rate: float = Field(default=0.001, ge=0, le=0.1)
    stop_loss_pct: Optional[float] = Field(default=None, gt=0, le=1)
    take_profit_pct: Optional[float] = Field(default=None, gt=0, le=10)


class MAIndicatorConfig(BaseModel):
    fast_period: int = Field(default=5, ge=2, le=500)
    slow_period: int = Field(default=20, ge=3, le=1000)

    @model_validator(mode="after")
    def validate_periods(self) -> "MAIndicatorConfig":
        if self.fast_period >= self.slow_period:
            raise ValueError("ma.fast_period must be smaller than ma.slow_period")
        return self


class RSIIndicatorConfig(BaseModel):
    period: int = Field(default=14, ge=2, le=500)
    oversold: float = Field(default=30, ge=0, le=100)
    overbought: float = Field(default=70, ge=0, le=100)

    @model_validator(mode="after")
    def validate_band(self) -> "RSIIndicatorConfig":
        if self.oversold >= self.overbought:
            raise ValueError("rsi.oversold must be smaller than rsi.overbought")
        return self


class BOLLIndicatorConfig(BaseModel):
    period: int = Field(default=20, ge=2, le=500)
    std_dev: float = Field(default=2.0, ge=0.1, le=10)


class MACDIndicatorConfig(BaseModel):
    fast_period: int = Field(default=12, ge=2, le=500)
    slow_period: int = Field(default=26, ge=3, le=1000)
    signal_period: int = Field(default=9, ge=2, le=500)

    @model_validator(mode="after")
    def validate_periods(self) -> "MACDIndicatorConfig":
        if self.fast_period >= self.slow_period:
            raise ValueError("macd.fast_period must be smaller than macd.slow_period")
        return self


class KDJIndicatorConfig(BaseModel):
    k_period: int = Field(default=9, ge=2, le=500)
    d_period: int = Field(default=3, ge=2, le=500)


class IndicatorSet(BaseModel):
    ma: Optional[MAIndicatorConfig] = None
    rsi: Optional[RSIIndicatorConfig] = None
    boll: Optional[BOLLIndicatorConfig] = None
    macd: Optional[MACDIndicatorConfig] = None
    kdj: Optional[KDJIndicatorConfig] = None


class Condition(BaseModel):
    left: str
    operator: ComparisonOperator
    right: Union[str, float, int, bool]


class ConditionNode(BaseModel):
    type: NodeType
    operator: Optional[GroupOperator] = None
    children: List["ConditionNode"] = Field(default_factory=list)
    condition: Optional[Condition] = None

    @model_validator(mode="after")
    def validate_shape(self) -> "ConditionNode":
        if self.type == "condition":
            if self.condition is None:
                raise ValueError("condition node must include condition")
            if self.operator is not None or self.children:
                raise ValueError("condition node cannot include operator/children")
            return self

        if self.operator is None:
            raise ValueError("group node must include operator")
        if not self.children:
            raise ValueError("group node must include children")
        if self.condition is not None:
            raise ValueError("group node cannot include condition")
        if self.operator == "NOT" and len(self.children) != 1:
            raise ValueError("NOT group must contain exactly one child")
        if self.operator in {"AND", "OR"} and len(self.children) < 1:
            raise ValueError("AND/OR group must contain at least one child")
        return self


class LogicConfig(BaseModel):
    entry: ConditionNode
    exit: ConditionNode


class StrategyDSL(BaseModel):
    version: str = "1.0"
    instrument: InstrumentConfig
    window: WindowConfig
    portfolio: PortfolioConfig = Field(default_factory=PortfolioConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    indicators: IndicatorSet = Field(default_factory=IndicatorSet)
    logic: LogicConfig
    strategy_template: Optional[Literal["MA", "RSI", "BOLL", "MACD", "KDJ"]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ParseTrace(BaseModel):
    provider: str
    model: str
    attempts: int = 0
    fallback_used: bool = False
    warnings: List[str] = Field(default_factory=list)
    raw_outputs: List[str] = Field(default_factory=list)


class ParseResult(BaseModel):
    dsl: StrategyDSL
    summary: str
    warnings: List[str] = Field(default_factory=list)
    confirmation_token: str
    trace: ParseTrace


class BacktestExecutionRequest(BaseModel):
    confirmation_token: Optional[str] = None
    dsl: Optional[StrategyDSL] = None

    @model_validator(mode="after")
    def validate_payload(self) -> "BacktestExecutionRequest":
        if not self.confirmation_token and self.dsl is None:
            raise ValueError("Either confirmation_token or dsl is required")
        return self


ConditionNode.model_rebuild()

