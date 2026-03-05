"""
简单测试 - 验证新架构的基本功能
"""

import sys
import os
from datetime import datetime

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("开始测试通用回测系统...")
print("="*80)

# 测试 1：导入模块
print("\n[测试 1] 导入模块...")
try:
    from core import (
        BacktestEngine,
        PerformanceAnalyzer,
        SimpleExecutor,
        Bar,
        Signal,
        SignalType
    )
    from data import MockDataAdapter
    from strategies import MAStrategy
    print("✓ 模块导入成功")
except Exception as e:
    print(f"✗ 模块导入失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 2：创建回测引擎
print("\n[测试 2] 创建回测引擎...")
try:
    config = {
        'symbol': 'TEST',
        'start_date': '2023-01-01',
        'end_date': '2023-06-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    engine = BacktestEngine(config)
    print("✓ 回测引擎创建成功")
except Exception as e:
    print(f"✗ 回测引擎创建失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 3：设置组件
print("\n[测试 3] 设置组件...")
try:
    engine.set_data_adapter(MockDataAdapter(seed=42))
    engine.set_strategy(MAStrategy({'fast_period': 5, 'slow_period': 20}))
    engine.set_executor(SimpleExecutor({
        'commission_rate': 0.001,
        'slippage_rate': 0.001
    }))
    print("✓ 组件设置成功")
except Exception as e:
    print(f"✗ 组件设置失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 4：运行回测
print("\n[测试 4] 运行回测...")
try:
    result = engine.run()
    print("✓ 回测运行成功")
except Exception as e:
    print(f"✗ 回测运行失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 5：查看结果
print("\n[测试 5] 查看回测结果...")
try:
    print(result.report())
    print("✓ 结果展示成功")
except Exception as e:
    print(f"✗ 结果展示失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 测试 6：绩效分析
print("\n[测试 6] 绩效分析...")
try:
    analyzer = PerformanceAnalyzer(result)
    print(analyzer.generate_report())
    print("✓ 绩效分析成功")
except Exception as e:
    print(f"✗ 绩效分析失败：{e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*80)
print("所有测试通过！通用回测系统运行正常！")
print("="*80)
