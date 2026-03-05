"""测试价格修复"""
from integration import run_backtest_with_new_arch

# 测试 AAPL
params = {
    'symbol': 'AAPL',
    'strategy': 'MA',
    'startDate': '2023-01-01',
    'endDate': '2023-01-31',
    'initialCapital': 100000,
    'indicatorParams': {
        'fastPeriod': 5,
        'slowPeriod': 20
    },
    'useRealData': False,
    'commissionRate': 0.001,
    'slippageRate': 0.001
}

print("测试 AAPL 模拟数据回测...")
result = run_backtest_with_new_arch(params, "测试苹果股票")

print(f"\n价格数据（前 5 天）:")
for i, bar in enumerate(result['priceData'][:5]):
    print(f"{bar['date']}: Open=${bar['open']:.2f}, High=${bar['high']:.2f}, Low=${bar['low']:.2f}, Close=${bar['close']:.2f}")

print(f"\n回测结果:")
print(f"标的：{result['symbol']}")
print(f"初始资金：¥{result['initialCapital']:,.2f}")
print(f"最终权益：¥{result['finalEquity']:,.2f}")
print(f"总收益率：{result['totalReturn']:.2f}%")

# 测试黄金
print("\n" + "="*60)
print("测试 GC=F 黄金模拟数据回测...")
params['symbol'] = 'GC=F'
result = run_backtest_with_new_arch(params, "测试黄金")

print(f"\n价格数据（前 5 天）:")
for i, bar in enumerate(result['priceData'][:5]):
    print(f"{bar['date']}: Open=${bar['open']:.2f}, High=${bar['high']:.2f}, Low=${bar['low']:.2f}, Close=${bar['close']:.2f}")

print(f"\n回测结果:")
print(f"标的：{result['symbol']}")
print(f"初始资金：¥{result['initialCapital']:,.2f}")
print(f"最终权益：¥{result['finalEquity']:,.2f}")
print(f"总收益率：{result['totalReturn']:.2f}%")
