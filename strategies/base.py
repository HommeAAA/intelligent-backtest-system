"""
策略模块

包含策略基类和多种内置交易策略：
- Strategy: 策略抽象基类
- MAStrategy: 均线交叉策略
- RSIStrategy: RSI 超买超卖策略
- BollingerBandsStrategy: 布林带策略
- MACDStrategy: MACD 策略
- KDJStrategy: KDJ 策略
"""

import sys
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict

# 添加父目录到路径以便导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Bar, Signal, SignalType
from core.indicators import Indicator


class Strategy(ABC):
    """
    策略抽象基类
    
    所有策略都必须继承这个基类并实现 generate_signal 方法
    策略的唯一职责就是生成信号，不关心执行细节
    
    Attributes:
        config: 策略配置参数
        name: 策略名称
        data: 当前使用的数据
        current_index: 当前索引
    """
    
    def __init__(self, config: dict = None):
        """
        初始化策略
        
        Args:
            config: 策略配置参数
        """
        self.config = config or {}
        self.name = self.config.get('name', self.__class__.__name__)
        self.data = []
        self.current_index = 0
    
    @abstractmethod
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        """
        生成交易信号 - 核心方法
        
        Args:
            bars: 历史 K 线数据列表（包含当前 K 线）
            current_index: 当前 K 线索引
        
        Returns:
            Signal: 交易信号（BUY/SELL/HOLD）
        """
        pass
    
    def on_start(self):
        """回测开始时调用（可选的初始化钩子）"""
        pass
    
    def on_stop(self):
        """回测结束时调用（可选的清理钩子）"""
        pass
    
    def set_data(self, bars: List[Bar]):
        """设置数据"""
        self.data = bars
    
    def warmup_period(self) -> int:
        """
        返回策略需要的预热期（用于计算指标）
        
        Returns:
            int: 需要的最小数据点数
        """
        return 0


class MAStrategy(Strategy):
    """
    均线交叉策略
    
    当短期均线上穿长期均线时买入（金叉）
    当短期均线下穿长期均线时卖出（死叉）
    
    配置参数：
    - fast_period: 短期均线周期（默认 5）
    - slow_period: 长期均线周期（默认 20）
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.fast_period = self.config.get('fast_period', 5)
        self.slow_period = self.config.get('slow_period', 20)
        self.name = f"MA({self.fast_period}/{self.slow_period})"
    
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        # 检查是否有足够的数据
        if current_index < self.slow_period:
            return Signal(
                type=SignalType.HOLD,
                timestamp=bars[current_index].timestamp,
                price=bars[current_index].close,
                strategy_name=self.name
            )
        
        # 计算均线
        closes = [bar.close for bar in bars[:current_index+1]]
        fast_ma = Indicator.sma(closes, self.fast_period)
        slow_ma = Indicator.sma(closes, self.slow_period)
        
        current_price = bars[current_index].close
        
        # 检查交叉信号
        prev_fast = fast_ma[current_index - 1]
        prev_slow = slow_ma[current_index - 1]
        curr_fast = fast_ma[current_index]
        curr_slow = slow_ma[current_index]
        
        if prev_fast is not None and prev_slow is not None:
            # 金叉：短线上穿长线
            if prev_fast <= prev_slow and curr_fast > curr_slow:
                return Signal(
                    type=SignalType.BUY,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'fast_ma': curr_fast,
                        'slow_ma': curr_slow
                    }
                )
            # 死叉：短线下穿长线
            elif prev_fast >= prev_slow and curr_fast < curr_slow:
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'fast_ma': curr_fast,
                        'slow_ma': curr_slow
                    }
                )
        
        return Signal(
            type=SignalType.HOLD,
            timestamp=bars[current_index].timestamp,
            price=current_price,
            strategy_name=self.name
        )
    
    def warmup_period(self) -> int:
        return self.slow_period


class RSIStrategy(Strategy):
    """
    RSI 超买超卖策略
    
    当 RSI 跌破超卖线时买入
    当 RSI 突破超买线时卖出
    
    配置参数：
    - period: RSI 周期（默认 14）
    - oversold: 超卖线（默认 30）
    - overbought: 超买线（默认 70）
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.period = self.config.get('period', 14)
        self.oversold = self.config.get('oversold', 30)
        self.overbought = self.config.get('overbought', 70)
        self.name = f"RSI({self.period})"
    
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        if current_index < self.period + 1:
            return Signal(
                type=SignalType.HOLD,
                timestamp=bars[current_index].timestamp,
                price=bars[current_index].close,
                strategy_name=self.name
            )
        
        closes = [bar.close for bar in bars[:current_index+1]]
        rsi = Indicator.rsi(closes, self.period)
        
        current_price = bars[current_index].close
        current_rsi = rsi[current_index]
        prev_rsi = rsi[current_index - 1] if current_index > 0 else None
        
        if prev_rsi is not None and current_rsi is not None:
            # 超卖：RSI 跌破超卖线
            if prev_rsi >= self.oversold and current_rsi < self.oversold:
                return Signal(
                    type=SignalType.BUY,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={'rsi': current_rsi}
                )
            # 超买：RSI 突破超买线
            elif prev_rsi <= self.overbought and current_rsi > self.overbought:
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={'rsi': current_rsi}
                )
        
        return Signal(
            type=SignalType.HOLD,
            timestamp=bars[current_index].timestamp,
            price=bars[current_index].close,
            strategy_name=self.name
        )
    
    def warmup_period(self) -> int:
        return self.period + 1


class BollingerBandsStrategy(Strategy):
    """
    布林带策略
    
    价格跌破下轨时买入
    价格突破上轨时卖出
    
    配置参数：
    - period: 周期（默认 20）
    - std_dev: 标准差倍数（默认 2.0）
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.period = self.config.get('period', 20)
        self.std_dev = self.config.get('std_dev', 2.0)
        self.name = f"BOLL({self.period},{self.std_dev})"
    
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        if current_index < self.period:
            return Signal(
                type=SignalType.HOLD,
                timestamp=bars[current_index].timestamp,
                price=bars[current_index].close,
                strategy_name=self.name
            )
        
        closes = [bar.close for bar in bars[:current_index+1]]
        middle, upper, lower = Indicator.bollinger_bands(closes, self.period, self.std_dev)
        
        current_price = bars[current_index].close
        current_lower = lower[current_index]
        current_upper = upper[current_index]
        
        if current_lower is not None and current_upper is not None:
            # 价格跌破下轨 - 买入信号
            if current_price < current_lower:
                return Signal(
                    type=SignalType.BUY,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'lower_band': current_lower,
                        'upper_band': current_upper
                    }
                )
            # 价格突破上轨 - 卖出信号
            elif current_price > current_upper:
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'lower_band': current_lower,
                        'upper_band': current_upper
                    }
                )
        
        return Signal(
            type=SignalType.HOLD,
            timestamp=bars[current_index].timestamp,
            price=bars[current_index].close,
            strategy_name=self.name
        )
    
    def warmup_period(self) -> int:
        return self.period


class MACDStrategy(Strategy):
    """
    MACD 策略
    
    当 MACD 线上穿信号线时买入
    当 MACD 线下穿信号线时卖出
    
    配置参数：
    - fast_period: 快线周期（默认 12）
    - slow_period: 慢线周期（默认 26）
    - signal_period: 信号线周期（默认 9）
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.fast_period = self.config.get('fast_period', 12)
        self.slow_period = self.config.get('slow_period', 26)
        self.signal_period = self.config.get('signal_period', 9)
        self.name = f"MACD({self.fast_period},{self.slow_period},{self.signal_period})"
    
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        if current_index < self.slow_period + self.signal_period:
            return Signal(
                type=SignalType.HOLD,
                timestamp=bars[current_index].timestamp,
                price=bars[current_index].close,
                strategy_name=self.name
            )
        
        closes = [bar.close for bar in bars[:current_index+1]]
        macd_line, signal_line, _ = Indicator.macd(
            closes,
            self.fast_period,
            self.slow_period,
            self.signal_period
        )
        
        current_price = bars[current_index].close
        current_macd = macd_line[current_index]
        current_signal = signal_line[current_index]
        prev_macd = macd_line[current_index - 1] if current_index > 0 else None
        prev_signal = signal_line[current_index - 1] if current_index > 0 else None
        
        if (prev_macd is not None and prev_signal is not None and
            current_macd is not None and current_signal is not None):
            # 金叉：MACD 线上穿信号线
            if prev_macd <= prev_signal and current_macd > current_signal:
                return Signal(
                    type=SignalType.BUY,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'macd': current_macd,
                        'signal': current_signal
                    }
                )
            # 死叉：MACD 线下穿信号线
            elif prev_macd >= prev_signal and current_macd < current_signal:
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'macd': current_macd,
                        'signal': current_signal
                    }
                )
        
        return Signal(
            type=SignalType.HOLD,
            timestamp=bars[current_index].timestamp,
            price=bars[current_index].close,
            strategy_name=self.name
        )
    
    def warmup_period(self) -> int:
        return self.slow_period + self.signal_period


class KDJStrategy(Strategy):
    """
    KDJ 策略
    
    当 K 线上穿 D 线且 K<20 时买入
    当 K 线下穿 D 线且 K>80 时卖出
    
    配置参数：
    - k_period: K 值周期（默认 9）
    - d_period: D 值周期（默认 3）
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.k_period = self.config.get('k_period', 9)
        self.d_period = self.config.get('d_period', 3)
        self.name = f"KDJ({self.k_period},{self.d_period})"
    
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        if current_index < self.k_period:
            return Signal(
                type=SignalType.HOLD,
                timestamp=bars[current_index].timestamp,
                price=bars[current_index].close,
                strategy_name=self.name
            )
        
        highs = [bar.high for bar in bars[:current_index+1]]
        lows = [bar.low for bar in bars[:current_index+1]]
        closes = [bar.close for bar in bars[:current_index+1]]
        
        k_values, d_values, _ = Indicator.kdj(highs, lows, closes, self.k_period, self.d_period)
        
        current_price = bars[current_index].close
        current_k = k_values[current_index]
        current_d = d_values[current_index]
        prev_k = k_values[current_index - 1] if current_index > 0 else None
        prev_d = d_values[current_index - 1] if current_index > 0 else None
        
        if (prev_k is not None and prev_d is not None and
            current_k is not None and current_d is not None):
            # 金叉且 K<20 - 买入信号
            if prev_k <= prev_d and current_k > current_d and current_k < 20:
                return Signal(
                    type=SignalType.BUY,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'k': current_k,
                        'd': current_d
                    }
                )
            # 死叉且 K>80 - 卖出信号
            elif prev_k >= prev_d and current_k < current_d and current_k > 80:
                return Signal(
                    type=SignalType.SELL,
                    timestamp=bars[current_index].timestamp,
                    price=current_price,
                    strength=1.0,
                    strategy_name=self.name,
                    metadata={
                        'k': current_k,
                        'd': current_d
                    }
                )
        
        return Signal(
            type=SignalType.HOLD,
            timestamp=bars[current_index].timestamp,
            price=bars[current_index].close,
            strategy_name=self.name
        )
    
    def warmup_period(self) -> int:
        return self.k_period


__all__ = [
    'Strategy',
    'MAStrategy',
    'RSIStrategy',
    'BollingerBandsStrategy',
    'MACDStrategy',
    'KDJStrategy'
]
