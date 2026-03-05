"""
核心模块

包含回测系统的核心数据模型、技术指标、执行器、仓位管理和绩效评估
"""

from .models import (
    SignalType,
    Bar,
    Signal,
    Order,
    Trade,
    Position,
    Portfolio,
    BacktestResult
)

from .indicators import Indicator
from .executor import OrderExecutor, SimpleExecutor, PercentageExecutor, FixedSharesExecutor
from .position import PositionManager
from .engine import BacktestEngine
from .performance import PerformanceAnalyzer

__all__ = [
    'SignalType',
    'Bar',
    'Signal',
    'Order',
    'Trade',
    'Position',
    'Portfolio',
    'BacktestResult',
    'Indicator',
    'OrderExecutor',
    'SimpleExecutor',
    'PercentageExecutor',
    'FixedSharesExecutor',
    'PositionManager',
    'BacktestEngine',
    'PerformanceAnalyzer'
]
