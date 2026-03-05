"""
数据层模块

提供多种数据适配器用于获取金融市场数据
"""

from .adapters import (
    DataAdapter,
    MockDataAdapter,
    YFinanceAdapter,
    CSVDataAdapter
)

__all__ = [
    'DataAdapter',
    'MockDataAdapter',
    'YFinanceAdapter',
    'CSVDataAdapter'
]
