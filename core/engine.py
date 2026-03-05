"""
回测引擎模块

负责整个回测流程的控制和调度
"""

import sys
import os
from datetime import datetime
from typing import List, Dict, Optional

# 添加父目录到路径以便导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import Bar, Signal, SignalType, BacktestResult
from core.position import PositionManager
from core.executor import OrderExecutor
from strategies.base import Strategy
from data.adapters import DataAdapter


class BacktestEngine:
    """
    回测引擎 - 核心驱动
    
    负责整个回测流程的控制和调度
    
    配置参数：
    - symbol: 交易标的代码
    - start_date: 开始日期 (YYYY-MM-DD)
    - end_date: 结束日期 (YYYY-MM-DD)
    - initial_capital: 初始资金
    - timeframe: 时间周期 (1d, 1wk, 1mo 等)
    """
    
    def __init__(self, config: dict = None):
        """
        初始化回测引擎
        
        Args:
            config: 回测配置参数
        """
        self.config = config or {}
        
        # 回测配置
        self.symbol = self.config.get('symbol', 'AAPL')
        self.start_date = self.config.get('start_date', '2023-01-01')
        self.end_date = self.config.get('end_date', '2024-01-01')
        self.initial_capital = self.config.get('initial_capital', 100000)
        self.timeframe = self.config.get('timeframe', '1d')
        
        # 组件
        self.data_adapter: Optional[DataAdapter] = None
        self.strategy: Optional[Strategy] = None
        self.executor: Optional[OrderExecutor] = None
        self.position_manager: Optional[PositionManager] = None
        
        # 结果数据
        self.bars: List[Bar] = []
        self.equity_curve: List[Dict] = []
    
    def set_data_adapter(self, adapter: DataAdapter):
        """
        设置数据适配器
        
        Args:
            adapter: 数据适配器实例
        """
        self.data_adapter = adapter
    
    def set_strategy(self, strategy: Strategy):
        """
        设置策略
        
        Args:
            strategy: 策略实例
        """
        self.strategy = strategy
    
    def set_executor(self, executor: OrderExecutor):
        """
        设置订单执行器
        
        Args:
            executor: 订单执行器实例
        """
        self.executor = executor
    
    def run(self) -> BacktestResult:
        """
        运行回测
        
        Returns:
            BacktestResult: 回测结果
        """
        # 验证配置
        self._validate_config()
        
        # 获取数据
        print(f"正在获取 {self.symbol} 的数据...")
        self.bars = self.data_adapter.get_bars(
            self.symbol,
            datetime.strptime(self.start_date, '%Y-%m-%d'),
            datetime.strptime(self.end_date, '%Y-%m-%d'),
            self.timeframe
        )
        
        if not self.bars:
            raise ValueError(f"未获取到 {self.symbol} 的数据")
        
        print(f"获取到 {len(self.bars)} 根 K 线")
        
        # 初始化
        self.position_manager = PositionManager(self.initial_capital, self.symbol)
        self.strategy.set_data(self.bars)
        self.strategy.on_start()
        
        # 权益曲线记录
        self.equity_curve = []
        
        # 主回测循环
        warmup_period = self.strategy.warmup_period()
        
        print(f"开始回测... (预热期：{warmup_period})")
        
        for i in range(len(self.bars)):
            bar = self.bars[i]
            
            # 更新仓位价格
            self.position_manager.update_positions(bar)
            
            # 跳过预热期
            if i < warmup_period:
                self.equity_curve.append({
                    'date': bar.timestamp,
                    'equity': self.position_manager.get_current_equity()
                })
                continue
            
            # 生成信号
            signal = self.strategy.generate_signal(self.bars, i)
            
            # 处理信号
            self.position_manager.process_signal(signal, bar, self.executor)
            
            # 记录权益
            self.equity_curve.append({
                'date': bar.timestamp,
                'equity': self.position_manager.get_current_equity()
            })
        
        # 结束处理
        self.strategy.on_stop()
        
        # 强制平仓（如果还有持仓）
        self._close_all_positions()
        
        # 计算绩效指标
        performance = self._calculate_performance()
        
        # 创建回测结果
        result = BacktestResult(
            symbol=self.symbol,
            strategy_name=self.strategy.name,
            start_date=self.start_date,
            end_date=self.end_date,
            initial_capital=self.initial_capital,
            final_equity=self.position_manager.get_current_equity(),
            total_return=performance['total_return'],
            total_trades=len([t for t in self.position_manager.trades if not t.is_open]),
            win_rate=performance['win_rate'],
            max_drawdown=performance['max_drawdown'],
            sharpe_ratio=performance['sharpe_ratio'],
            trades=self.position_manager.trades,
            equity_curve=self.equity_curve,
            bars=self.bars
        )
        
        print(f"回测完成！总收益率：{result.total_return:.2f}%")
        
        return result
    
    def _validate_config(self):
        """验证配置"""
        if self.data_adapter is None:
            raise ValueError("未设置数据适配器")
        if self.strategy is None:
            raise ValueError("未设置策略")
        if self.executor is None:
            raise ValueError("未设置订单执行器")
        if not self.data_adapter.is_available():
            raise ValueError("数据适配器不可用")
    
    def _close_all_positions(self):
        """强制平仓所有持仓"""
        if not self.bars:
            return
        
        last_bar = self.bars[-1]
        self.position_manager.close_all_positions(last_bar, self.executor)
    
    def _calculate_performance(self) -> Dict:
        """
        计算绩效指标
        
        Returns:
            Dict: 绩效指标字典
        """
        equities = [point['equity'] for point in self.equity_curve]
        
        # 总收益率
        total_return = (equities[-1] - self.initial_capital) / self.initial_capital * 100
        
        # 胜率
        closed_trades = [t for t in self.position_manager.trades if not t.is_open]
        winning_trades = sum(1 for t in closed_trades if t.pnl > 0)
        win_rate = (winning_trades / len(closed_trades) * 100) if closed_trades else 0
        
        # 最大回撤
        max_drawdown = self._calculate_max_drawdown(equities)
        
        # 夏普比率
        sharpe_ratio = self._calculate_sharpe_ratio(equities)
        
        return {
            'total_return': total_return,
            'win_rate': win_rate,
            'max_drawdown': max_drawdown,
            'sharpe_ratio': sharpe_ratio
        }
    
    def _calculate_max_drawdown(self, equities: List[float]) -> float:
        """
        计算最大回撤
        
        Args:
            equities: 权益曲线数据
        
        Returns:
            float: 最大回撤百分比
        """
        peak = equities[0]
        max_dd = 0
        
        for equity in equities:
            if equity > peak:
                peak = equity
            drawdown = (peak - equity) / peak * 100
            if drawdown > max_dd:
                max_dd = drawdown
        
        return max_dd
    
    def _calculate_sharpe_ratio(self, equities: List[float]) -> float:
        """
        计算夏普比率
        
        Args:
            equities: 权益曲线数据
        
        Returns:
            float: 夏普比率
        """
        import numpy as np
        
        # 计算日收益率
        returns = []
        for i in range(1, len(equities)):
            daily_return = (equities[i] - equities[i-1]) / equities[i-1]
            returns.append(daily_return)
        
        if len(returns) == 0:
            return 0
        
        # 年化夏普比率（假设无风险利率为 0）
        returns_array = np.array(returns)
        mean_return = np.mean(returns_array)
        std_return = np.std(returns_array)
        
        if std_return == 0:
            return 0
        
        sharpe = mean_return / std_return * np.sqrt(252)  # 年化
        return sharpe


__all__ = ['BacktestEngine']
