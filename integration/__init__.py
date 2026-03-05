"""
集成层模块

连接新旧系统架构
"""

from .adapter import BacktestAdapter, run_backtest_with_new_arch

__all__ = [
    'BacktestAdapter',
    'run_backtest_with_new_arch'
]
