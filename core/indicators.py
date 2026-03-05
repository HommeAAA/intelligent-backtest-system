"""
技术指标模块

提供常用的技术分析指标计算：
- SMA: 简单移动平均线
- EMA: 指数移动平均线
- RSI: 相对强弱指标
- MACD: 指数平滑异同移动平均线
- Bollinger Bands: 布林带
- KDJ: 随机指标
"""

import numpy as np
from typing import List, Tuple, Optional


class Indicator:
    """
    技术指标计算工具类
    
    提供静态方法计算各种技术指标
    所有方法都返回与输入等长的列表，不足的部分用 None 填充
    """
    
    @staticmethod
    def sma(prices: List[float], period: int) -> List[Optional[float]]:
        """
        简单移动平均线 (Simple Moving Average)
        
        Args:
            prices: 价格序列
            period: 周期
        
        Returns:
            SMA 值列表，前 period-1 个值为 None
        """
        if len(prices) < period:
            return [None] * len(prices)
        
        result = []
        for i in range(len(prices)):
            if i < period - 1:
                result.append(None)
            else:
                avg = sum(prices[i-period+1:i+1]) / period
                result.append(avg)
        
        return result
    
    @staticmethod
    def ema(prices: List[float], period: int) -> List[Optional[float]]:
        """
        指数移动平均线 (Exponential Moving Average)
        
        Args:
            prices: 价格序列
            period: 周期
        
        Returns:
            EMA 值列表
        """
        if len(prices) < period:
            return [None] * len(prices)
        
        multiplier = 2 / (period + 1)
        ema = [None] * len(prices)
        
        # 第一个 EMA 使用 SMA
        ema[period - 1] = sum(prices[:period]) / period
        
        # 计算后续 EMA
        for i in range(period, len(prices)):
            ema[i] = (prices[i] - ema[i-1]) * multiplier + ema[i-1]
        
        return ema
    
    @staticmethod
    def rsi(prices: List[float], period: int = 14) -> List[Optional[float]]:
        """
        相对强弱指标 (Relative Strength Index)
        
        RSI = 100 - 100 / (1 + RS)
        RS = 平均涨幅 / 平均跌幅
        
        Args:
            prices: 价格序列
            period: 周期（默认 14）
        
        Returns:
            RSI 值列表，范围 0-100
        """
        if len(prices) < period + 1:
            return [None] * len(prices)
        
        # 计算价格变化
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        
        # 分离涨幅和跌幅
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        # 初始化
        rsi = [None] * len(prices)
        
        # 第一个周期的平均涨幅和跌幅
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        
        # 第一个 RSI 值
        if avg_loss == 0:
            rsi[period] = 100
        else:
            rs = avg_gain / avg_loss
            rsi[period] = 100 - (100 / (1 + rs))
        
        # 计算后续 RSI 值（使用平滑方法）
        for i in range(period, len(deltas)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
            
            if avg_loss == 0:
                rsi[i+1] = 100
            else:
                rs = avg_gain / avg_loss
                rsi[i+1] = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def bollinger_bands(
        prices: List[float],
        period: int = 20,
        std_dev: float = 2.0
    ) -> Tuple[List[Optional[float]], List[Optional[float]], List[Optional[float]]]:
        """
        布林带 (Bollinger Bands)
        
        由三条线组成：
        - 中轨：SMA(prices, period)
        - 上轨：中轨 + std_dev * 标准差
        - 下轨：中轨 - std_dev * 标准差
        
        Args:
            prices: 价格序列
            period: 周期（默认 20）
            std_dev: 标准差倍数（默认 2.0）
        
        Returns:
            (middle, upper, lower) 三条线的元组
        """
        if len(prices) < period:
            return ([None]*len(prices), [None]*len(prices), [None]*len(prices))
        
        # 计算中轨（SMA）
        middle = Indicator.sma(prices, period)
        upper = []
        lower = []
        
        for i in range(len(prices)):
            if i < period - 1 or middle[i] is None:
                upper.append(None)
                lower.append(None)
            else:
                # 计算标准差
                window = prices[i-period+1:i+1]
                std = np.std(window)
                upper.append(middle[i] + std_dev * std)
                lower.append(middle[i] - std_dev * std)
        
        return middle, upper, lower
    
    @staticmethod
    def macd(
        prices: List[float],
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> Tuple[List[Optional[float]], List[Optional[float]], List[Optional[float]]]:
        """
        MACD 指标 (Moving Average Convergence Divergence)
        
        由三部分组成：
        - MACD 线：快线 EMA - 慢线 EMA
        - 信号线：MACD 线的 EMA
        - 柱状图：MACD 线 - 信号线
        
        Args:
            prices: 价格序列
            fast_period: 快线周期（默认 12）
            slow_period: 慢线周期（默认 26）
            signal_period: 信号线周期（默认 9）
        
        Returns:
            (macd_line, signal_line, histogram) 的元组
        """
        # 计算快慢 EMA
        fast_ema = Indicator.ema(prices, fast_period)
        slow_ema = Indicator.ema(prices, slow_period)
        
        # 计算 MACD 线
        macd_line = []
        for i in range(len(prices)):
            if fast_ema[i] is None or slow_ema[i] is None:
                macd_line.append(None)
            else:
                macd_line.append(fast_ema[i] - slow_ema[i])
        
        # 计算信号线（MACD 线的 EMA）
        signal_line = [None] * len(prices)
        valid_macd = [(i, v) for i, v in enumerate(macd_line) if v is not None]
        
        if len(valid_macd) >= signal_period:
            macd_values = [v for _, v in valid_macd]
            indices = [i for i, _ in valid_macd]
            signal_ema = Indicator.ema(macd_values, signal_period)
            
            for i, ema_val in zip(indices, signal_ema):
                signal_line[i] = ema_val
        
        # 计算柱状图
        histogram = []
        for i in range(len(prices)):
            if macd_line[i] is None or signal_line[i] is None:
                histogram.append(None)
            else:
                histogram.append(macd_line[i] - signal_line[i])
        
        return macd_line, signal_line, histogram
    
    @staticmethod
    def kdj(
        highs: List[float],
        lows: List[float],
        closes: List[float],
        k_period: int = 9,
        d_period: int = 3
    ) -> Tuple[List[Optional[float]], List[Optional[float]], List[Optional[float]]]:
        """
        KDJ 指标（随机指标）
        
        由三条线组成：
        - K 线：快速随机线
        - D 线：慢速随机线（K 的 SMA）
        - J 线：3K - 2D
        
        RSV = (收盘价 - N 日最低价) / (N 日最高价 - N 日最低价) * 100
        K = 2/3 * 前 K + 1/3 * RSV
        D = 2/3 * 前 D + 1/3 * K
        J = 3K - 2D
        
        Args:
            highs: 最高价序列
            lows: 最低价序列
            closes: 收盘价序列
            k_period: K 值周期（默认 9）
            d_period: D 值周期（默认 3）
        
        Returns:
            (k_values, d_values, j_values) 的元组
        """
        if len(closes) < k_period:
            return ([None]*len(closes), [None]*len(closes), [None]*len(closes))
        
        # 计算 RSV (Raw Stochastic Value)
        rsv = []
        for i in range(len(closes)):
            if i < k_period - 1:
                rsv.append(None)
            else:
                window_high = max(highs[i-k_period+1:i+1])
                window_low = min(lows[i-k_period+1:i+1])
                if window_high == window_low:
                    rsv.append(50)
                else:
                    rsv.append((closes[i] - window_low) / (window_high - window_low) * 100)
        
        # 初始化
        k_values = [None] * len(closes)
        d_values = [None] * len(closes)
        j_values = [None] * len(closes)
        
        # 找到第一个有效的 RSV 值
        valid_rsv = [(i, v) for i, v in enumerate(rsv) if v is not None]
        if not valid_rsv:
            return k_values, d_values, j_values
        
        # 初始 K 值设为 50
        k_values[valid_rsv[0][0]] = 50
        
        # 计算 K 值
        for i in range(1, len(valid_rsv)):
            idx, rsv_val = valid_rsv[i]
            prev_idx = valid_rsv[i-1][0]
            k_values[idx] = (2/3) * k_values[prev_idx] + (1/3) * rsv_val
        
        # 计算 D 值（K 值的 SMA）
        valid_k = [(i, v) for i, v in enumerate(k_values) if v is not None]
        if len(valid_k) >= d_period:
            for i in range(d_period-1, len(valid_k)):
                window = [valid_k[j][1] for j in range(i-d_period+1, i+1)]
                d_values[valid_k[i][0]] = sum(window) / len(window)
        
        # 计算 J 值
        for i in range(len(closes)):
            if k_values[i] is not None and d_values[i] is not None:
                j_values[i] = 3 * k_values[i] - 2 * d_values[i]
        
        return k_values, d_values, j_values
    
    @staticmethod
    def atr(
        highs: List[float],
        lows: List[float],
        closes: List[float],
        period: int = 14
    ) -> List[Optional[float]]:
        """
        平均真实波幅 (Average True Range)
        
        TR = max(High-Low, |High-Close_prev|, |Low-Close_prev|)
        ATR = TR 的 MA
        
        Args:
            highs: 最高价序列
            lows: 最低价序列
            closes: 收盘价序列
            period: 周期（默认 14）
        
        Returns:
            ATR 值列表
        """
        if len(closes) < period + 1:
            return [None] * len(closes)
        
        # 计算真实波幅 (True Range)
        tr = [None] + [
            max(
                highs[i] - lows[i],
                abs(highs[i] - closes[i-1]),
                abs(lows[i] - closes[i-1])
            )
            for i in range(1, len(closes))
        ]
        
        # 计算 ATR
        atr = [None] * len(closes)
        atr[period] = sum(tr[1:period+1]) / period
        
        for i in range(period + 1, len(closes)):
            atr[i] = (atr[i-1] * (period - 1) + tr[i]) / period
        
        return atr
    
    @staticmethod
    def vwap(
        highs: List[float],
        lows: List[float],
        closes: List[float],
        volumes: List[float]
    ) -> List[Optional[float]]:
        """
        成交量加权平均价 (Volume Weighted Average Price)
        
        VWAP = cumsum(typical_price * volume) / cumsum(volume)
        typical_price = (High + Low + Close) / 3
        
        Args:
            highs: 最高价序列
            lows: 最低价序列
            closes: 收盘价序列
            volumes: 成交量序列
        
        Returns:
            VWAP 值列表
        """
        if len(highs) != len(lows) or len(highs) != len(closes):
            raise ValueError("价格序列长度必须一致")
        
        if len(volumes) != len(highs):
            volumes = [1.0] * len(highs)  # 如果没有成交量，假设相等
        
        vwap = []
        cum_pv = 0  # 累计价格*成交量
        cum_v = 0   # 累计成交量
        
        for i in range(len(highs)):
            typical_price = (highs[i] + lows[i] + closes[i]) / 3
            cum_pv += typical_price * volumes[i]
            cum_v += volumes[i]
            
            if cum_v == 0:
                vwap.append(None)
            else:
                vwap.append(cum_pv / cum_v)
        
        return vwap


__all__ = ['Indicator']
