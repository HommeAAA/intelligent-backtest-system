"""检查价格数据问题"""
from core import BacktestEngine, SimpleExecutor
from data import MockDataAdapter
from strategies import MAStrategy

config = {
    'symbol': 'AAPL',
    'start_date': '2023-01-01',
    'end_date': '2023-01-10',
    'initial_capital': 100000
}

engine = BacktestEngine(config)
engine.set_data_adapter(MockDataAdapter(seed=42, initial_price=150.0))
engine.set_strategy(MAStrategy({'fast_period': 5, 'slow_period': 20}))
engine.set_executor(SimpleExecutor({}))

result = engine.run()

print('\n价格数据:')
for bar in result.bars[:5]:
    print(f'{bar.timestamp.date()}: Open={bar.open:.2f}, High={bar.high:.2f}, Low={bar.low:.2f}, Close={bar.close:.2f}')

print('\n权益曲线:')
for point in result.equity_curve[:5]:
    print(f'{point["date"]}: Equity={point["equity"]:.2f}')
