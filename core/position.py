"""
仓位管理模块

负责管理所有持仓，处理开仓和平仓逻辑
"""

import sys
import os
from typing import List, Optional, Dict

# 添加父目录到路径以便导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Signal, SignalType, Order, Portfolio, Position, Trade, Bar
from core.executor import OrderExecutor


class PositionManager:
    """
    仓位管理器
    
    负责管理所有持仓，处理开仓和平仓逻辑
    
    Attributes:
        portfolio: 账户权益对象
        trades: 所有交易记录
        orders: 所有订单
        symbol: 当前管理的交易标的
    """
    
    def __init__(self, initial_capital: float, symbol: str = 'DEFAULT'):
        """
        初始化仓位管理器
        
        Args:
            initial_capital: 初始资金
            symbol: 交易标的代码
        """
        self.portfolio = Portfolio(
            initial_capital=initial_capital,
            cash=initial_capital,
            positions={}
        )
        self.trades: List[Trade] = []
        self.orders: List[Order] = []
        self.symbol = symbol
    
    def process_signal(
        self,
        signal: Signal,
        bar: Bar,
        executor: OrderExecutor
    ) -> Optional[Trade]:
        """
        处理交易信号
        
        Args:
            signal: 交易信号
            bar: 当前 K 线
            executor: 订单执行器
        
        Returns:
            Trade: 如果产生新交易则返回，否则返回 None
        """
        # 执行订单
        order = executor.execute(signal, self.portfolio, bar)
        
        if order is None:
            return None
        
        self.orders.append(order)
        
        # 更新仓位
        if signal.is_buy:
            return self._process_buy_order(order, bar)
        elif signal.is_sell:
            return self._process_sell_order(order, bar)
        
        return None
    
    def _process_buy_order(self, order: Order, bar: Bar) -> Trade:
        """
        处理买入订单
        
        Args:
            order: 买入订单
            bar: 当前 K 线
        
        Returns:
            Trade: 新创建的交易记录
        """
        # 更新仓位
        position = Position(
            symbol=self.symbol,
            shares=order.shares,
            entry_price=order.price,
            current_price=bar.close,
            entry_time=order.timestamp
        )
        
        self.portfolio.add_position(position)
        
        # 扣除资金
        self.portfolio.cash -= order.total_cost
        
        # 创建交易记录
        trade = Trade(
            id=order.id,
            entry_order=order,
            entry_time=order.timestamp,
            entry_price=order.price,
            shares=order.shares
        )
        
        self.trades.append(trade)
        
        return trade
    
    def _process_sell_order(self, order: Order, bar: Bar) -> Optional[Trade]:
        """
        处理卖出订单
        
        Args:
            order: 卖出订单
            bar: 当前 K 线
        
        Returns:
            Trade: 更新的交易记录，如果没有持仓则返回 None
        """
        position = self.portfolio.get_position(self.symbol)
        
        if position is None or position.shares == 0:
            return None
        
        # 更新交易记录
        for trade in reversed(self.trades):
            if trade.is_open and trade.shares == position.shares:
                trade.exit_order = order
                trade.exit_time = order.timestamp
                trade.exit_price = order.price
                
                # 计算盈亏
                trade.pnl = (order.price - trade.entry_price) * order.shares - order.commission
                if trade.entry_price > 0:
                    trade.pnl_pct = (order.price / trade.entry_price - 1) * 100
                break
        
        # 增加资金
        self.portfolio.cash += order.shares * order.price - order.commission
        
        # 清空仓位
        position.shares = 0
        position.entry_price = 0
        
        return None
    
    def update_positions(self, bar: Bar):
        """
        更新当前仓位的价格
        
        Args:
            bar: 当前 K 线
        """
        for position in self.portfolio.positions.values():
            if position.shares > 0:
                position.current_price = bar.close
    
    def get_current_equity(self) -> float:
        """
        获取当前总权益
        
        Returns:
            float: 总权益
        """
        return self.portfolio.total_equity
    
    def get_position(self, symbol: str = None) -> Optional[Position]:
        """
        获取指定仓位
        
        Args:
            symbol: 交易标的代码
        
        Returns:
            Position: 仓位对象
        """
        if symbol is None:
            symbol = self.symbol
        return self.portfolio.get_position(symbol)
    
    def close_all_positions(self, bar: Bar, executor: OrderExecutor):
        """
        强制平仓所有持仓
        
        Args:
            bar: 当前 K 线
            executor: 订单执行器
        """
        for symbol, position in list(self.portfolio.positions.items()):
            if position.shares > 0:
                # 创建平仓信号
                signal = Signal(
                    type=SignalType.SELL,
                    timestamp=bar.timestamp,
                    price=bar.close,
                    strategy_name=symbol
                )
                
                # 执行平仓
                order = executor.execute(signal, self.portfolio, bar)
                if order:
                    self.orders.append(order)
                    
                    # 更新交易记录
                    for trade in reversed(self.trades):
                        if trade.is_open:
                            trade.exit_order = order
                            trade.exit_time = bar.timestamp
                            trade.exit_price = order.price
                            trade.pnl = (order.price - trade.entry_price) * order.shares - order.commission
                            if trade.entry_price > 0:
                                trade.pnl_pct = (order.price / trade.entry_price - 1) * 100
                            break
                    
                    # 增加资金
                    self.portfolio.cash += order.shares * order.price - order.commission
                    position.shares = 0
    
    def get_statistics(self) -> Dict:
        """
        获取仓位统计信息
        
        Returns:
            Dict: 统计信息
        """
        closed_trades = [t for t in self.trades if not t.is_open]
        winning_trades = sum(1 for t in closed_trades if t.pnl > 0)
        losing_trades = sum(1 for t in closed_trades if t.pnl < 0)
        
        total_profit = sum(t.pnl for t in closed_trades if t.pnl > 0)
        total_loss = sum(abs(t.pnl) for t in closed_trades if t.pnl < 0)
        
        return {
            'total_trades': len(closed_trades),
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': (winning_trades / len(closed_trades) * 100) if closed_trades else 0,
            'total_profit': total_profit,
            'total_loss': total_loss,
            'net_profit': total_profit - total_loss,
            'current_equity': self.get_current_equity(),
            'cash': self.portfolio.cash,
            'positions': len([p for p in self.portfolio.positions.values() if p.shares > 0])
        }


__all__ = ['PositionManager']
