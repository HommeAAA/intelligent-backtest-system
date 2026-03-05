"""
核心数据模型模块

定义了回测系统的基础数据结构：
- Bar: K 线数据
- Signal: 交易信号
- Order: 订单
- Trade: 交易记录
- Position: 仓位
- Portfolio: 账户权益
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional


class SignalType(Enum):
    """信号类型枚举"""
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class Bar:
    """
    K 线数据类
    
    Attributes:
        timestamp: 时间戳
        open: 开盘价
        high: 最高价
        low: 最低价
        close: 收盘价
        volume: 成交量
    """
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0
    
    @property
    def typical_price(self) -> float:
        """典型价格"""
        return (self.high + self.low + self.close) / 3
    
    @property
    def range(self) -> float:
        """K 线范围"""
        return self.high - self.low
    
    @property
    def is_bullish(self) -> bool:
        """是否阳线"""
        return self.close > self.open
    
    @property
    def is_bearish(self) -> bool:
        """是否阴线"""
        return self.close < self.open


@dataclass
class Signal:
    """
    交易信号类
    
    所有策略的输出都是这个统一的信号
    
    Attributes:
        type: 信号类型 (BUY/SELL/HOLD)
        timestamp: 信号时间
        price: 信号价格
        strength: 信号强度 (0.0-1.0)
        strategy_name: 策略名称
        metadata: 附加信息（用于调试和分析）
    """
    type: SignalType
    timestamp: datetime
    price: float
    strength: float = 1.0
    strategy_name: str = ""
    metadata: Dict = field(default_factory=dict)
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    @property
    def is_buy(self) -> bool:
        """是否买入信号"""
        return self.type == SignalType.BUY
    
    @property
    def is_sell(self) -> bool:
        """是否卖出信号"""
        return self.type == SignalType.SELL
    
    @property
    def is_hold(self) -> bool:
        """是否持有信号"""
        return self.type == SignalType.HOLD
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'type': self.type.value,
            'timestamp': self.timestamp.isoformat(),
            'price': self.price,
            'strength': self.strength,
            'strategy_name': self.strategy_name,
            'metadata': self.metadata
        }


@dataclass
class Order:
    """
    交易订单类
    
    Attributes:
        id: 订单 ID
        signal: 原始信号
        shares: 交易数量
        price: 执行价格
        commission: 手续费
        slippage: 滑点成本
        timestamp: 订单时间
        status: 订单状态
    """
    id: str
    signal: Signal
    shares: int
    price: float
    commission: float = 0.0
    slippage: float = 0.0
    timestamp: datetime = None
    status: str = "PENDING"
    
    @property
    def total_cost(self) -> float:
        """总成本（含手续费和滑点）"""
        return self.shares * self.price + self.commission + self.slippage
    
    @property
    def trade_value(self) -> float:
        """交易价值"""
        return self.shares * self.price
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'id': self.id,
            'type': self.signal.type.value,
            'shares': self.shares,
            'price': self.price,
            'commission': self.commission,
            'slippage': self.slippage,
            'total_cost': self.total_cost,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'status': self.status
        }


@dataclass
class Trade:
    """
    交易记录类
    
    Attributes:
        id: 交易 ID
        entry_order: 开仓订单
        exit_order: 平仓订单
        entry_time: 开仓时间
        exit_time: 平仓时间
        entry_price: 开仓价格
        exit_price: 平仓价格
        shares: 交易数量
        pnl: 盈亏
        pnl_pct: 盈亏百分比
        mae: 最大不利偏移 (Maximum Adverse Excursion)
        mfe: 最大有利偏移 (Maximum Favorable Excursion)
    """
    id: str
    entry_order: Order
    exit_order: Optional[Order] = None
    entry_time: Optional[datetime] = None
    exit_time: Optional[datetime] = None
    entry_price: Optional[float] = None
    exit_price: Optional[float] = None
    shares: int = 0
    pnl: float = 0.0
    pnl_pct: float = 0.0
    mae: Optional[float] = None
    mfe: Optional[float] = None
    
    def __post_init__(self):
        if self.entry_order:
            self.entry_time = self.entry_order.timestamp
            self.entry_price = self.entry_order.price
            self.shares = self.entry_order.shares
    
    @property
    def is_open(self) -> bool:
        """是否未平仓"""
        return self.exit_order is None
    
    @property
    def duration(self) -> Optional[timedelta]:
        """持仓时长"""
        if self.is_open or not self.exit_time or not self.entry_time:
            return None
        return self.exit_time - self.entry_time
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'id': self.id,
            'entry_time': self.entry_time.isoformat() if self.entry_time else None,
            'exit_time': self.exit_time.isoformat() if self.exit_time else None,
            'entry_price': self.entry_price,
            'exit_price': self.exit_price,
            'shares': self.shares,
            'pnl': self.pnl,
            'pnl_pct': self.pnl_pct,
            'is_open': self.is_open,
            'duration': self.duration.total_seconds() if self.duration else None
        }


@dataclass
class Position:
    """
    仓位类
    
    Attributes:
        symbol: 交易标的代码
        shares: 持仓数量
        entry_price: 开仓价格
        current_price: 当前价格
        entry_time: 开仓时间
    """
    symbol: str
    shares: int = 0
    entry_price: float = 0.0
    current_price: float = 0.0
    entry_time: Optional[datetime] = None
    
    @property
    def market_value(self) -> float:
        """市值"""
        return self.shares * self.current_price
    
    @property
    def cost_basis(self) -> float:
        """成本基础"""
        return self.shares * self.entry_price
    
    @property
    def unrealized_pnl(self) -> float:
        """未实现盈亏"""
        return self.market_value - self.cost_basis
    
    @property
    def unrealized_pnl_pct(self) -> float:
        """未实现盈亏百分比"""
        if self.cost_basis == 0:
            return 0.0
        return self.unrealized_pnl / self.cost_basis * 100
    
    def is_long(self) -> bool:
        """是否多头仓位"""
        return self.shares > 0
    
    def is_short(self) -> bool:
        """是否空头仓位"""
        return self.shares < 0
    
    def is_flat(self) -> bool:
        """是否空仓"""
        return self.shares == 0
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'symbol': self.symbol,
            'shares': self.shares,
            'entry_price': self.entry_price,
            'current_price': self.current_price,
            'market_value': self.market_value,
            'unrealized_pnl': self.unrealized_pnl,
            'unrealized_pnl_pct': self.unrealized_pnl_pct,
            'is_long': self.is_long(),
            'entry_time': self.entry_time.isoformat() if self.entry_time else None
        }


@dataclass
class Portfolio:
    """
    账户权益类
    
    Attributes:
        initial_capital: 初始资金
        cash: 现金
        positions: 仓位字典
    """
    initial_capital: float
    cash: float
    positions: Dict[str, Position] = field(default_factory=dict)
    
    @property
    def total_market_value(self) -> float:
        """总持仓市值"""
        return sum(pos.market_value for pos in self.positions.values())
    
    @property
    def total_equity(self) -> float:
        """总权益"""
        return self.cash + self.total_market_value
    
    @property
    def total_return(self) -> float:
        """总收益率"""
        return (self.total_equity - self.initial_capital) / self.initial_capital * 100
    
    @property
    def total_return_pct(self) -> float:
        """总收益率百分比"""
        return self.total_return
    
    def available_cash(self, required_margin: float = 0) -> float:
        """可用资金"""
        return max(0, self.cash - required_margin)
    
    def get_position(self, symbol: str) -> Optional[Position]:
        """获取指定仓位"""
        return self.positions.get(symbol)
    
    def add_position(self, position: Position):
        """添加仓位"""
        self.positions[position.symbol] = position
    
    def remove_position(self, symbol: str):
        """移除仓位"""
        if symbol in self.positions:
            del self.positions[symbol]
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'initial_capital': self.initial_capital,
            'cash': self.cash,
            'total_market_value': self.total_market_value,
            'total_equity': self.total_equity,
            'total_return': self.total_return,
            'positions': {k: v.to_dict() for k, v in self.positions.items()}
        }


@dataclass
class BacktestResult:
    """
    回测结果类
    
    Attributes:
        symbol: 交易标的
        strategy_name: 策略名称
        start_date: 开始日期
        end_date: 结束日期
        initial_capital: 初始资金
        final_equity: 最终权益
        total_return: 总收益率
        total_trades: 交易次数
        win_rate: 胜率
        max_drawdown: 最大回撤
        sharpe_ratio: 夏普比率
        trades: 交易记录列表
        equity_curve: 权益曲线数据
        bars: K 线数据列表
    """
    symbol: str
    strategy_name: str
    start_date: str
    end_date: str
    initial_capital: float
    final_equity: float
    total_return: float
    total_trades: int
    win_rate: float
    max_drawdown: float
    sharpe_ratio: float
    trades: List[Trade]
    equity_curve: List[Dict]
    bars: List[Bar]
    
    def report(self) -> str:
        """生成回测报告"""
        report = f"""
╔══════════════════════════════════════════════════════════╗
║                    回测结果报告                           ║
╠══════════════════════════════════════════════════════════╣
║ 标的：{self.symbol:<50} ║
║ 策略：{self.strategy_name:<50} ║
║ 时间范围：{self.start_date} ~ {self.end_date}                    ║
╠══════════════════════════════════════════════════════════╣
║ 初始资金：¥{self.initial_capital:>20,.2f}                      ║
║ 最终权益：¥{self.final_equity:>20,.2f}                      ║
║ 总收益率：{self.total_return:>20.2f}%                       ║
╠══════════════════════════════════════════════════════════╣
║ 交易次数：{self.total_trades:>20}                          ║
║ 胜率：{self.win_rate:>20.2f}%                       ║
║ 最大回撤：{self.max_drawdown:>20.2f}%                       ║
║ 夏普比率：{self.sharpe_ratio:>20.2f}                          ║
╚══════════════════════════════════════════════════════════╝
"""
        return report
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'symbol': self.symbol,
            'strategy_name': self.strategy_name,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'initial_capital': self.initial_capital,
            'final_equity': self.final_equity,
            'total_return': self.total_return,
            'total_trades': self.total_trades,
            'win_rate': self.win_rate,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
            'trades': [t.to_dict() for t in self.trades],
            'equity_curve': self.equity_curve
        }
