"""
执行层模块

负责订单执行、滑点处理和手续费计算
"""

import sys
import os
import uuid
from abc import ABC, abstractmethod
from typing import Optional

# 添加父目录到路径以便导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Signal, SignalType, Order, Portfolio, Bar


class OrderExecutor(ABC):
    """
    订单执行器抽象基类
    
    所有订单执行器都必须继承这个基类
    """
    
    @abstractmethod
    def execute(self, signal: Signal, portfolio: Portfolio, bar: Bar) -> Optional[Order]:
        """
        执行订单
        
        Args:
            signal: 交易信号
            portfolio: 当前账户状态
            bar: 当前 K 线
        
        Returns:
            Order: 执行的订单，如果不执行则返回 None
        """
        pass


class SimpleExecutor(OrderExecutor):
    """
    简单执行器
    
    考虑滑点和手续费的订单执行器
    适用于大多数回测场景
    
    配置参数：
    - commission_rate: 手续费率（默认 0.001 = 0.1%）
    - slippage_rate: 滑点率（默认 0.001 = 0.1%）
    - position_sizing: 仓位管理方式（'all_in' 或 'fixed'）
    - fixed_shares: 固定交易数量（当 position_sizing='fixed' 时使用）
    """
    
    def __init__(self, config: dict = None):
        """
        初始化执行器
        
        Args:
            config: 执行器配置
        """
        self.config = config or {}
        self.commission_rate = self.config.get('commission_rate', 0.001)
        self.slippage_rate = self.config.get('slippage_rate', 0.001)
        self.position_sizing = self.config.get('position_sizing', 'all_in')
        self.fixed_shares = self.config.get('fixed_shares', 100)
    
    def execute(self, signal: Signal, portfolio: Portfolio, bar: Bar) -> Optional[Order]:
        """
        执行订单逻辑
        
        Args:
            signal: 交易信号
            portfolio: 当前账户状态
            bar: 当前 K 线
        
        Returns:
            Order: 执行的订单
        """
        if signal.is_hold:
            return None
        
        # 计算执行价格（考虑滑点）
        if signal.is_buy:
            execution_price = bar.close * (1 + self.slippage_rate)
        else:  # SELL
            execution_price = bar.close * (1 - self.slippage_rate)
        
        # 计算可交易数量
        if signal.is_buy:
            shares = self._calculate_buy_shares(portfolio, execution_price)
        else:
            shares = self._calculate_sell_shares(signal, portfolio)
        
        if shares <= 0:
            return None
        
        # 计算手续费和滑点
        trade_value = shares * execution_price
        commission = trade_value * self.commission_rate
        slippage = shares * abs(execution_price - bar.close)
        
        # 创建订单
        order = Order(
            id=self._generate_order_id(),
            signal=signal,
            shares=shares,
            price=execution_price,
            commission=commission,
            slippage=slippage,
            timestamp=signal.timestamp,
            status="FILLED"
        )
        
        return order
    
    def _calculate_buy_shares(self, portfolio: Portfolio, price: float) -> int:
        """
        计算买入数量
        
        Args:
            portfolio: 当前账户状态
            price: 执行价格
        
        Returns:
            int: 买入数量
        """
        if self.position_sizing == 'fixed':
            return self.fixed_shares
        
        # all_in 模式：全仓买入
        available_cash = portfolio.cash
        max_shares = int(available_cash / (price * (1 + self.commission_rate)))
        return max_shares
    
    def _calculate_sell_shares(self, signal: Signal, portfolio: Portfolio) -> int:
        """
        计算卖出数量
        
        Args:
            signal: 交易信号
            portfolio: 当前账户状态
        
        Returns:
            int: 卖出数量
        """
        # 获取仓位（使用策略名作为标识）
        symbol = signal.strategy_name.split('_')[0] if signal.strategy_name else 'DEFAULT'
        position = portfolio.get_position(symbol)
        
        if position is None or position.shares == 0:
            return 0
        
        return position.shares
    
    def _generate_order_id(self) -> str:
        """生成订单 ID"""
        return str(uuid.uuid4())[:8]


class PercentageExecutor(SimpleExecutor):
    """
    百分比仓位执行器
    
    按账户权益的固定百分比进行交易
    适用于风险管理和仓位控制
    
    配置参数：
    - percentage: 每次交易使用的资金比例（默认 1.0 = 100%）
    - 其他参数继承自 SimpleExecutor
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.percentage = self.config.get('percentage', 1.0)
        self.position_sizing = 'percentage'
    
    def _calculate_buy_shares(self, portfolio: Portfolio, price: float) -> int:
        """
        按百分比计算买入数量
        
        Args:
            portfolio: 当前账户状态
            price: 执行价格
        
        Returns:
            int: 买入数量
        """
        target_cash = portfolio.total_equity * self.percentage
        available_cash = min(portfolio.cash, target_cash)
        
        if available_cash <= 0:
            return 0
        
        max_shares = int(available_cash / (price * (1 + self.commission_rate)))
        return max_shares


class FixedSharesExecutor(SimpleExecutor):
    """
    固定数量执行器
    
    每次交易固定数量的股票/合约
    适用于测试和简单的策略
    
    配置参数：
    - shares: 固定交易数量（默认 100）
    """
    
    def __init__(self, config: dict = None):
        super().__init__(config)
        self.fixed_shares = self.config.get('shares', 100)
        self.position_sizing = 'fixed'


__all__ = [
    'OrderExecutor',
    'SimpleExecutor',
    'PercentageExecutor',
    'FixedSharesExecutor'
]
