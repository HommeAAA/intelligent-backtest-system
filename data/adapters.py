"""
数据层模块

提供多种数据适配器：
- DataAdapter: 抽象基类
- MockDataAdapter: 模拟数据适配器
- YFinanceAdapter: Yahoo Finance 真实数据适配器
- CSVDataAdapter: CSV 文件数据适配器
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import List
import sys
import os

# 添加父目录到路径以便导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Bar


class DataAdapter(ABC):
    """
    数据适配器抽象基类
    
    所有数据适配器都必须继承这个基类
    """
    
    @abstractmethod
    def get_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d"
    ) -> List[Bar]:
        """
        获取 K 线数据
        
        Args:
            symbol: 交易标的代码
            start: 开始时间
            end: 结束时间
            timeframe: 时间周期 (1m, 5m, 15m, 1h, 1d, 1w, 1M)
        
        Returns:
            K 线数据列表，按时间升序排列
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        检查数据源是否可用
        
        Returns:
            bool: 数据源是否可用
        """
        pass


class MockDataAdapter(DataAdapter):
    """
    模拟数据适配器
    
    生成随机价格数据用于测试，使用几何布朗运动模拟真实价格走势
    """
    
    def __init__(self, seed: int = None, initial_price: float = 100.0):
        """
        初始化模拟数据适配器
        
        Args:
            seed: 随机种子，用于复现结果
            initial_price: 初始价格
        """
        self.seed = seed
        self.initial_price = initial_price
    
    def get_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d"
    ) -> List[Bar]:
        """
        生成模拟 K 线数据
        
        使用几何布朗运动生成价格序列：
        dS = μSdt + σSdW
        
        其中：
        - μ = 0 (无漂移)
        - σ = 0.02 (日波动率 2%)
        - dW = 维纳过程增量
        """
        import random
        import numpy as np
        
        if self.seed is not None:
            random.seed(self.seed)
            np.random.seed(self.seed)
        
        # 计算数据点数量
        days = (end - start).days
        if timeframe == "1d":
            n_bars = max(1, days)
        else:
            # 其他时间周期（简化处理）
            n_bars = max(1, days * 24)
        
        # 生成随机收益率序列（几何布朗运动）
        daily_returns = np.random.randn(n_bars) * 0.02  # 日波动率 2%
        price_multipliers = np.exp(daily_returns)
        price_series = self.initial_price * np.cumprod(price_multipliers)
        
        bars = []
        for i in range(n_bars):
            date = start + timedelta(days=i)
            close_price = price_series[i]
            
            # 生成 OHLC 数据
            daily_range = close_price * 0.02 * abs(np.random.randn())
            open_price = close_price + np.random.uniform(-daily_range * 0.5, daily_range * 0.5)
            high_price = max(open_price, close_price) + abs(np.random.randn()) * daily_range * 0.3
            low_price = min(open_price, close_price) - abs(np.random.randn()) * daily_range * 0.3
            
            # 确保 high >= low
            high_price = max(high_price, low_price)
            low_price = min(low_price, high_price)
            
            bars.append(Bar(
                timestamp=date,
                open=open_price,
                high=high_price,
                low=low_price,
                close=close_price,
                volume=int(np.random.uniform(1e6, 1e7))
            ))
        
        return bars
    
    def is_available(self) -> bool:
        """模拟数据始终可用"""
        return True


class YFinanceAdapter(DataAdapter):
    """
    Yahoo Finance 数据适配器
    
    从 Yahoo Finance 获取真实的金融市场数据
    支持股票、ETF、指数、期货、加密货币等
    """
    
    def __init__(self):
        """初始化 Yahoo Finance 适配器"""
        try:
            import yfinance
            self.yf = yfinance
            self._available = True
        except ImportError:
            self._available = False
            self.yf = None
    
    def get_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d"
    ) -> List[Bar]:
        """
        从 Yahoo Finance 获取真实数据
        
        Args:
            symbol: 交易标的代码（如 AAPL, 600519.SS, GC=F, BTC-USD）
            start: 开始时间
            end: 结束时间
            timeframe: 时间周期（1d, 1wk, 1mo 等）
        
        Returns:
            K 线数据列表
        """
        if not self.is_available():
            raise RuntimeError("yfinance 未安装，请运行：pip install yfinance")
        
        try:
            ticker = self.yf.Ticker(symbol)
            df = ticker.history(start=start, end=end)
            
            if df.empty:
                print(f"警告：未获取到 {symbol} 的数据")
                return []
            
            bars = []
            for idx, row in df.iterrows():
                # 处理可能的 NaN 值
                volume = int(row['Volume']) if 'Volume' in df.columns and not np.isnan(row['Volume']) else 0
                
                bars.append(Bar(
                    timestamp=idx.to_pydatetime(),
                    open=float(row['Open']),
                    high=float(row['High']),
                    low=float(row['Low']),
                    close=float(row['Close']),
                    volume=volume
                ))
            
            return bars
        
        except Exception as e:
            print(f"获取数据失败：{e}")
            return []
    
    def is_available(self) -> bool:
        """检查 yfinance 是否可用"""
        return self._available


class CSVDataAdapter(DataAdapter):
    """
    CSV 文件数据适配器
    
    从 CSV 文件加载历史数据
    支持的 CSV 格式：
    date,open,high,low,close,volume
    2023-01-01,100.0,102.0,99.0,101.0,1000000
    """
    
    def __init__(
        self,
        file_path: str,
        date_column: str = 'date',
        date_format: str = '%Y-%m-%d'
    ):
        """
        初始化 CSV 数据适配器
        
        Args:
            file_path: CSV 文件路径
            date_column: 日期列名
            date_format: 日期格式
        """
        self.file_path = file_path
        self.date_column = date_column
        self.date_format = date_format
        self._cache = None
    
    def get_bars(
        self,
        symbol: str,
        start: datetime,
        end: datetime,
        timeframe: str = "1d"
    ) -> List[Bar]:
        """
        从 CSV 文件加载数据
        
        Args:
            symbol: 交易标的代码（CSV 适配器忽略此参数）
            start: 开始时间
            end: 结束时间
            timeframe: 时间周期
        
        Returns:
            K 线数据列表
        """
        try:
            import pandas as pd
            
            if self._cache is None:
                self._cache = pd.read_csv(self.file_path)
                self._cache[self.date_column] = pd.to_datetime(self._cache[self.date_column])
            
            df = self._cache
            df = df[(df[self.date_column] >= start) & (df[self.date_column] <= end)]
            
            bars = []
            for _, row in df.iterrows():
                bars.append(Bar(
                    timestamp=row[self.date_column].to_pydatetime(),
                    open=float(row['open']),
                    high=float(row['high']),
                    low=float(row['low']),
                    close=float(row['close']),
                    volume=float(row['volume']) if 'volume' in df.columns else 0
                ))
            
            return bars
        
        except Exception as e:
            print(f"读取 CSV 文件失败：{e}")
            return []
    
    def is_available(self) -> bool:
        """检查 CSV 文件是否存在"""
        import os
        return os.path.exists(self.file_path)


__all__ = [
    'DataAdapter',
    'MockDataAdapter',
    'YFinanceAdapter',
    'CSVDataAdapter'
]
