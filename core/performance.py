"""
绩效评估系统

提供全面的回测绩效分析功能
"""

import sys
import os
from datetime import datetime
from typing import Dict, List

# 添加父目录到路径以便导入
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import BacktestResult


class PerformanceAnalyzer:
    """
    绩效分析器
    
    提供全面的回测绩效分析功能
    
    Attributes:
        result: 回测结果对象
        equities: 权益曲线数据
        closed_trades: 已平仓交易列表
    """
    
    def __init__(self, result: BacktestResult):
        """
        初始化绩效分析器
        
        Args:
            result: 回测结果对象
        """
        self.result = result
        self.equities = [point['equity'] for point in result.equity_curve]
        self.closed_trades = [t for t in result.trades if not t.is_open]
    
    def calculate_all_metrics(self) -> Dict:
        """
        计算所有绩效指标
        
        Returns:
            Dict: 包含所有绩效指标的字典
        """
        metrics = {}
        
        # 收益指标
        metrics['total_return'] = self.calculate_total_return()
        metrics['annualized_return'] = self.calculate_annualized_return()
        metrics['total_profit'] = self.calculate_total_profit()
        
        # 风险指标
        metrics['max_drawdown'] = self.calculate_max_drawdown()
        metrics['volatility'] = self.calculate_volatility()
        metrics['var_95'] = self.calculate_var(0.95)
        
        # 风险调整收益
        metrics['sharpe_ratio'] = self.calculate_sharpe_ratio()
        metrics['sortino_ratio'] = self.calculate_sortino_ratio()
        metrics['calmar_ratio'] = self.calculate_calmar_ratio()
        
        # 交易统计
        metrics['total_trades'] = len(self.closed_trades)
        metrics['win_rate'] = self.calculate_win_rate()
        metrics['profit_loss_ratio'] = self.calculate_profit_loss_ratio()
        metrics['avg_win'] = self.calculate_avg_win()
        metrics['avg_loss'] = self.calculate_avg_loss()
        metrics['avg_duration'] = self.calculate_avg_duration()
        
        # 连续统计
        metrics['consecutive_wins'] = self.calculate_consecutive_wins()
        metrics['consecutive_losses'] = self.calculate_consecutive_losses()
        
        return metrics
    
    def calculate_total_return(self) -> float:
        """
        计算总收益率
        
        Returns:
            float: 总收益率百分比
        """
        return (self.equities[-1] - self.result.initial_capital) / self.result.initial_capital * 100
    
    def calculate_annualized_return(self) -> float:
        """
        计算年化收益率
        
        Returns:
            float: 年化收益率百分比
        """
        total_return = (self.equities[-1] / self.result.initial_capital) - 1
        days = (datetime.strptime(self.result.end_date, '%Y-%m-%d') - 
                datetime.strptime(self.result.start_date, '%Y-%m-%d')).days
        years = days / 365.25
        if years <= 0:
            return 0
        annualized = (1 + total_return) ** (1 / years) - 1
        return annualized * 100
    
    def calculate_total_profit(self) -> float:
        """
        计算总盈利
        
        Returns:
            float: 总盈利金额
        """
        return sum(t.pnl for t in self.closed_trades)
    
    def calculate_max_drawdown(self) -> float:
        """
        计算最大回撤
        
        Returns:
            float: 最大回撤百分比
        """
        peak = self.equities[0]
        max_dd = 0
        
        for equity in self.equities:
            if equity > peak:
                peak = equity
            drawdown = (peak - equity) / peak * 100
            if drawdown > max_dd:
                max_dd = drawdown
        
        return max_dd
    
    def calculate_volatility(self) -> float:
        """
        计算波动率（年化）
        
        Returns:
            float: 年化波动率百分比
        """
        import numpy as np
        
        returns = [(self.equities[i] - self.equities[i-1]) / self.equities[i-1] 
                   for i in range(1, len(self.equities))]
        
        if len(returns) == 0:
            return 0
        
        daily_volatility = np.std(returns)
        annualized_volatility = daily_volatility * np.sqrt(252)
        return annualized_volatility * 100
    
    def calculate_var(self, confidence_level: float = 0.95) -> float:
        """
        计算在险价值 (Value at Risk)
        
        Args:
            confidence_level: 置信水平（默认 95%）
        
        Returns:
            float: VaR 百分比
        """
        import numpy as np
        
        returns = [(self.equities[i] - self.equities[i-1]) / self.equities[i-1] 
                   for i in range(1, len(self.equities))]
        
        if len(returns) == 0:
            return 0
        
        var = np.percentile(returns, (1 - confidence_level) * 100)
        return abs(var) * 100
    
    def calculate_sharpe_ratio(self, risk_free_rate: float = 0.0) -> float:
        """
        计算夏普比率
        
        Args:
            risk_free_rate: 无风险利率（默认 0）
        
        Returns:
            float: 夏普比率
        """
        import numpy as np
        
        returns = [(self.equities[i] - self.equities[i-1]) / self.equities[i-1] 
                   for i in range(1, len(self.equities))]
        
        if len(returns) == 0:
            return 0
        
        excess_returns = [r - risk_free_rate/252 for r in returns]
        mean_return = np.mean(excess_returns)
        std_return = np.std(excess_returns)
        
        if std_return == 0:
            return 0
        
        sharpe = mean_return / std_return * np.sqrt(252)
        return sharpe
    
    def calculate_sortino_ratio(self, risk_free_rate: float = 0.0) -> float:
        """
        计算索提诺比率（只考虑下行波动）
        
        Args:
            risk_free_rate: 无风险利率（默认 0）
        
        Returns:
            float: 索提诺比率
        """
        import numpy as np
        
        returns = [(self.equities[i] - self.equities[i-1]) / self.equities[i-1] 
                   for i in range(1, len(self.equities))]
        
        if len(returns) == 0:
            return 0
        
        excess_returns = [r - risk_free_rate/252 for r in returns]
        mean_return = np.mean(excess_returns)
        
        # 只考虑负收益
        downside_returns = [r for r in excess_returns if r < 0]
        if len(downside_returns) == 0:
            return float('inf')
        
        downside_deviation = np.std(downside_returns)
        
        if downside_deviation == 0:
            return float('inf')
        
        sortino = mean_return / downside_deviation * np.sqrt(252)
        return sortino
    
    def calculate_calmar_ratio(self) -> float:
        """
        计算卡尔玛比率（年化收益/最大回撤）
        
        Returns:
            float: 卡尔玛比率
        """
        annualized_return = self.calculate_annualized_return() / 100
        max_drawdown = self.calculate_max_drawdown() / 100
        
        if max_drawdown == 0:
            return float('inf')
        
        return annualized_return / max_drawdown
    
    def calculate_win_rate(self) -> float:
        """
        计算胜率
        
        Returns:
            float: 胜率百分比
        """
        if not self.closed_trades:
            return 0
        
        winning_trades = sum(1 for t in self.closed_trades if t.pnl > 0)
        return winning_trades / len(self.closed_trades) * 100
    
    def calculate_profit_loss_ratio(self) -> float:
        """
        计算盈亏比
        
        Returns:
            float: 盈亏比
        """
        avg_win = self.calculate_avg_win()
        avg_loss = self.calculate_avg_loss()
        
        if avg_loss == 0:
            return float('inf')
        
        return avg_win / avg_loss
    
    def calculate_avg_win(self) -> float:
        """
        计算平均盈利
        
        Returns:
            float: 平均盈利金额
        """
        winning_trades = [t.pnl for t in self.closed_trades if t.pnl > 0]
        if not winning_trades:
            return 0
        return sum(winning_trades) / len(winning_trades)
    
    def calculate_avg_loss(self) -> float:
        """
        计算平均亏损
        
        Returns:
            float: 平均亏损金额
        """
        losing_trades = [abs(t.pnl) for t in self.closed_trades if t.pnl < 0]
        if not losing_trades:
            return 0
        return sum(losing_trades) / len(losing_trades)
    
    def calculate_avg_duration(self) -> float:
        """
        计算平均持仓时长（天）
        
        Returns:
            float: 平均持仓天数
        """
        durations = [t.duration.total_seconds() / 86400 
                     for t in self.closed_trades if t.duration is not None]
        if not durations:
            return 0
        return sum(durations) / len(durations)
    
    def calculate_consecutive_wins(self) -> int:
        """
        计算最大连续盈利次数
        
        Returns:
            int: 最大连续盈利次数
        """
        max_consecutive = 0
        current_consecutive = 0
        
        for trade in self.closed_trades:
            if trade.pnl > 0:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 0
        
        return max_consecutive
    
    def calculate_consecutive_losses(self) -> int:
        """
        计算最大连续亏损次数
        
        Returns:
            int: 最大连续亏损次数
        """
        max_consecutive = 0
        current_consecutive = 0
        
        for trade in self.closed_trades:
            if trade.pnl <= 0:
                current_consecutive += 1
                max_consecutive = max(max_consecutive, current_consecutive)
            else:
                current_consecutive = 0
        
        return max_consecutive
    
    def generate_report(self) -> str:
        """
        生成详细绩效报告
        
        Returns:
            str: 格式化的绩效报告
        """
        metrics = self.calculate_all_metrics()
        
        report = f"""
╔══════════════════════════════════════════════════════════╗
║                  绩效分析报告                             ║
╠══════════════════════════════════════════════════════════╣
║ 【收益指标】                                              ║
║   总收益率：    {metrics['total_return']:>10.2f}%                              ║
║   年化收益率：{metrics['annualized_return']:>10.2f}%                              ║
║   总盈利：      ¥{metrics['total_profit']:>18,.2f}                         ║
╠══════════════════════════════════════════════════════════╣
║ 【风险指标】                                              ║
║   最大回撤：    {metrics['max_drawdown']:>10.2f}%                              ║
║   波动率：      {metrics['volatility']:>10.2f}%                              ║
║   VaR(95%):     {metrics['var_95']:>10.2f}%                              ║
╠══════════════════════════════════════════════════════════╣
║ 【风险调整收益】                                          ║
║   夏普比率：    {metrics['sharpe_ratio']:>10.2f}                               ║
║   索提诺比率：  {metrics['sortino_ratio']:>10.2f}                               ║
║   卡尔玛比率：  {metrics['calmar_ratio']:>10.2f}                               ║
╠══════════════════════════════════════════════════════════╣
║ 【交易统计】                                              ║
║   交易次数：    {metrics['total_trades']:>10}                                  ║
║   胜率：        {metrics['win_rate']:>10.2f}%                              ║
║   盈亏比：      {metrics['profit_loss_ratio']:>10.2f}                               ║
║   平均盈利：    ¥{metrics['avg_win']:>18,.2f}                         ║
║   平均亏损：    ¥{metrics['avg_loss']:>18,.2f}                         ║
║   平均持仓天数：{metrics['avg_duration']:>10.1f}                              ║
╠══════════════════════════════════════════════════════════╣
║ 【连续统计】                                              ║
║   最大连续盈利：{metrics['consecutive_wins']:>10}                                  ║
║   最大连续亏损：{metrics['consecutive_losses']:>10}                                  ║
╚══════════════════════════════════════════════════════════╝
"""
        return report
    
    def to_dict(self) -> Dict:
        """
        转换为字典
        
        Returns:
            Dict: 所有绩效指标的字典
        """
        return self.calculate_all_metrics()


__all__ = ['PerformanceAnalyzer']
