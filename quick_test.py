"""
最小化测试 - 验证新架构
"""
import sys
sys.path.insert(0, '.')

print("测试通用回测系统核心模块...")
print("="*60)

# 测试导入
try:
    from core.models import Bar, Signal, SignalType
    print("✓ 数据模型导入成功")
except Exception as e:
    print(f"✗ 数据模型导入失败：{e}")
    sys.exit(1)

try:
    from core.indicators import Indicator
    print("✓ 技术指标导入成功")
except Exception as e:
    print(f"✗ 技术指标导入失败：{e}")
    sys.exit(1)

try:
    from core.executor import SimpleExecutor
    from core.position import PositionManager
    print("✓ 执行和仓位管理导入成功")
except Exception as e:
    print(f"✗ 执行和仓位管理导入失败：{e}")
    sys.exit(1)

try:
    from core.engine import BacktestEngine
    from core.performance import PerformanceAnalyzer
    print("✓ 回测引擎和绩效评估导入成功")
except Exception as e:
    print(f"✗ 回测引擎和绩效评估导入失败：{e}")
    sys.exit(1)

try:
    from data.adapters import MockDataAdapter
    print("✓ 数据适配器导入成功")
except Exception as e:
    print(f"✗ 数据适配器导入失败：{e}")
    sys.exit(1)

try:
    from strategies.base import MAStrategy, RSIStrategy
    print("✓ 策略模块导入成功")
except Exception as e:
    print(f"✗ 策略模块导入失败：{e}")
    sys.exit(1)

# 测试简单回测
print("\n运行简单回测测试...")
try:
    from datetime import datetime
    
    config = {
        'symbol': 'TEST',
        'start_date': '2023-01-01',
        'end_date': '2023-03-01',
        'initial_capital': 100000
    }
    
    engine = BacktestEngine(config)
    engine.set_data_adapter(MockDataAdapter(seed=42))
    engine.set_strategy(MAStrategy({'fast_period': 5, 'slow_period': 20}))
    engine.set_executor(SimpleExecutor({'commission_rate': 0.001}))
    
    result = engine.run()
    
    print(f"\n✓ 回测成功！")
    print(f"  标的：{result.symbol}")
    print(f"  策略：{result.strategy_name}")
    print(f"  总收益率：{result.total_return:.2f}%")
    print(f"  夏普比率：{result.sharpe_ratio:.2f}")
    print(f"  最大回撤：{result.max_drawdown:.2f}%")
    print(f"  胜率：{result.win_rate:.2f}%")
    
except Exception as e:
    print(f"✗ 回测失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*60)
print("所有测试通过！通用回测系统运行正常！✓")
print("="*60)
