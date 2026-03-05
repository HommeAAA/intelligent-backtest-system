# 通用回测系统核心模块

这是新实现的通用回测系统核心模块，基于"交易的本质就是买入和卖出"的理念设计。

## 📁 目录结构

```
backtest-system/
├── core/                      # 核心模块
│   ├── __init__.py           # 模块导出
│   ├── models.py             # 数据模型 (Bar, Signal, Order, Trade, Position, Portfolio)
│   ├── indicators.py         # 技术指标 (SMA, EMA, RSI, MACD, BOLL, KDJ)
│   ├── executor.py           # 订单执行器
│   ├── position.py           # 仓位管理
│   ├── engine.py             # 回测引擎
│   └── performance.py        # 绩效评估
├── data/                      # 数据层
│   ├── __init__.py
│   └── adapters.py           # 数据适配器 (Mock, YFinance, CSV)
├── strategies/                # 策略层
│   ├── __init__.py
│   └── base.py               # 策略基类和内置策略
├── example_usage.py          # 使用示例
└── test_new_arch.py          # 测试脚本
```

## 🎯 架构设计

### 四层架构

```
用户输入 → 配置解析 → 回测引擎
                      ├─→ 数据适配器 → Bar[]
                      ├─→ 策略 → Signal
                      ├─→ 执行器 → Order
                      ├─→ 仓位管理 → Position
                      └─→ 绩效分析 → Metrics
```

### 核心理念

**任何策略都只是生成 BUY/SELL/HOLD 信号**

- 策略层：负责生成信号
- 执行层：负责订单执行（滑点、手续费）
- 数据层：负责提供数据
- 绩效层：负责分析结果

## 🚀 快速开始

### 1. 基础回测

```python
from core import BacktestEngine, SimpleExecutor
from data import MockDataAdapter
from strategies import MAStrategy

# 配置回测
config = {
    'symbol': 'AAPL',
    'start_date': '2023-01-01',
    'end_date': '2024-01-01',
    'initial_capital': 100000
}

# 创建引擎
engine = BacktestEngine(config)

# 设置组件
engine.set_data_adapter(MockDataAdapter(seed=42))
engine.set_strategy(MAStrategy({'fast_period': 5, 'slow_period': 20}))
engine.set_executor(SimpleExecutor({
    'commission_rate': 0.001,
    'slippage_rate': 0.001
}))

# 运行回测
result = engine.run()

# 查看结果
print(result.report())

# 绩效分析
from core import PerformanceAnalyzer
analyzer = PerformanceAnalyzer(result)
print(analyzer.generate_report())
```

### 2. 使用真实数据

```python
from data import YFinanceAdapter

engine.set_data_adapter(YFinanceAdapter())
result = engine.run()
```

### 3. 自定义策略

```python
from strategies.base import Strategy
from core.models import Signal, SignalType, Bar
from typing import List

class MyCustomStrategy(Strategy):
    def generate_signal(self, bars: List[Bar], current_index: int) -> Signal:
        # 自定义逻辑
        if some_condition:
            return Signal(
                type=SignalType.BUY,
                timestamp=bars[current_index].timestamp,
                price=bars[current_index].close,
                strategy_name=self.name
            )
        return Signal(type=SignalType.HOLD, ...)

# 使用自定义策略
engine.set_strategy(MyCustomStrategy({'param': 'value'}))
```

## 📊 内置策略

- **MAStrategy**: 均线交叉策略
- **RSIStrategy**: RSI 超买超卖策略
- **BollingerBandsStrategy**: 布林带策略
- **MACDStrategy**: MACD 策略
- **KDJStrategy**: KDJ 策略

## 📈 绩效指标

- 总收益率、年化收益率
- 最大回撤、波动率、VaR
- 夏普比率、索提诺比率、卡尔玛比率
- 胜率、盈亏比、平均盈利/亏损
- 最大连续盈利/亏损

## 🔧 执行器类型

- **SimpleExecutor**: 简单执行器（考虑滑点和手续费）
- **PercentageExecutor**: 百分比仓位执行器
- **FixedSharesExecutor**: 固定数量执行器

## 📝 数据模型

### Bar (K 线)
```python
Bar(
    timestamp=datetime,
    open=100.0,
    high=102.0,
    low=99.0,
    close=101.0,
    volume=1000000
)
```

### Signal (信号)
```python
Signal(
    type=SignalType.BUY,
    timestamp=datetime,
    price=101.0,
    strength=1.0,
    strategy_name="MA(5/20)"
)
```

### Order (订单)
```python
Order(
    id="abc123",
    signal=signal,
    shares=100,
    price=101.0,
    commission=0.1,
    slippage=0.05
)
```

## 🧪 运行测试

```bash
python test_new_arch.py
```

## 📚 使用示例

```bash
python example_usage.py
```

## 🎯 架构优势

1. **真正的通用性**：任何策略都简化为生成信号
2. **完全解耦**：策略、执行、数据互相独立
3. **开闭原则**：新增策略只需继承 Strategy 基类
4. **配置驱动**：所有参数通过 dict 传递
5. **类型安全**：完整的数据模型和类型注解
6. **易于测试**：每个模块都可以独立测试
7. **高性能**：支持向量化计算
8. **可扩展**：支持添加新的数据源、执行器、策略

## 📄 许可证

MIT License

## ⚠️ 免责声明

本系统仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。
