"""
通用回测系统使用示例

这个文件展示了如何使用新的通用回测系统架构
"""

import sys
import os
from datetime import datetime

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import (
    BacktestEngine,
    PerformanceAnalyzer,
    SimpleExecutor
)
from data import MockDataAdapter, YFinanceAdapter
from strategies import (
    MAStrategy,
    RSIStrategy,
    BollingerBandsStrategy,
    MACDStrategy,
    KDJStrategy
)


def example_1_basic_backtest():
    """
    示例 1：基础回测 - 使用模拟数据的均线策略
    """
    print("\n" + "="*80)
    print("示例 1：基础回测 - 均线策略（模拟数据）")
    print("="*80)
    
    # 1. 配置回测
    config = {
        'symbol': 'AAPL',
        'start_date': '2023-01-01',
        'end_date': '2024-01-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    
    # 2. 创建引擎
    engine = BacktestEngine(config)
    
    # 3. 设置组件
    engine.set_data_adapter(MockDataAdapter(seed=42))
    engine.set_strategy(MAStrategy({'fast_period': 5, 'slow_period': 20}))
    engine.set_executor(SimpleExecutor({
        'commission_rate': 0.001,
        'slippage_rate': 0.001
    }))
    
    # 4. 运行回测
    result = engine.run()
    
    # 5. 查看结果
    print(result.report())
    
    # 6. 详细分析
    analyzer = PerformanceAnalyzer(result)
    print(analyzer.generate_report())
    
    return result


def example_2_rsi_strategy():
    """
    示例 2：RSI 策略回测
    """
    print("\n" + "="*80)
    print("示例 2：RSI 策略回测")
    print("="*80)
    
    config = {
        'symbol': 'GOOGL',
        'start_date': '2023-01-01',
        'end_date': '2024-06-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    
    engine = BacktestEngine(config)
    engine.set_data_adapter(MockDataAdapter(seed=123))
    engine.set_strategy(RSIStrategy({
        'period': 14,
        'oversold': 30,
        'overbought': 70
    }))
    engine.set_executor(SimpleExecutor({
        'commission_rate': 0.001,
        'slippage_rate': 0.001
    }))
    
    result = engine.run()
    print(result.report())
    
    return result


def example_3_bollinger_bands():
    """
    示例 3：布林带策略
    """
    print("\n" + "="*80)
    print("示例 3：布林带策略回测")
    print("="*80)
    
    config = {
        'symbol': 'MSFT',
        'start_date': '2023-01-01',
        'end_date': '2024-01-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    
    engine = BacktestEngine(config)
    engine.set_data_adapter(MockDataAdapter(seed=456))
    engine.set_strategy(BollingerBandsStrategy({
        'period': 20,
        'std_dev': 2.0
    }))
    engine.set_executor(SimpleExecutor({
        'commission_rate': 0.001,
        'slippage_rate': 0.001
    }))
    
    result = engine.run()
    print(result.report())
    
    return result


def example_4_macd_strategy():
    """
    示例 4：MACD 策略回测
    """
    print("\n" + "="*80)
    print("示例 4：MACD 策略回测")
    print("="*80)
    
    config = {
        'symbol': 'TSLA',
        'start_date': '2023-01-01',
        'end_date': '2024-01-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    
    engine = BacktestEngine(config)
    engine.set_data_adapter(MockDataAdapter(seed=789))
    engine.set_strategy(MACDStrategy({
        'fast_period': 12,
        'slow_period': 26,
        'signal_period': 9
    }))
    engine.set_executor(SimpleExecutor({
        'commission_rate': 0.001,
        'slippage_rate': 0.001
    }))
    
    result = engine.run()
    print(result.report())
    
    return result


def example_5_kdj_strategy():
    """
    示例 5：KDJ 策略回测
    """
    print("\n" + "="*80)
    print("示例 5：KDJ 策略回测")
    print("="*80)
    
    config = {
        'symbol': 'AMZN',
        'start_date': '2023-01-01',
        'end_date': '2024-01-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    
    engine = BacktestEngine(config)
    engine.set_data_adapter(MockDataAdapter(seed=321))
    engine.set_strategy(KDJStrategy({
        'k_period': 9,
        'd_period': 3
    }))
    engine.set_executor(SimpleExecutor({
        'commission_rate': 0.001,
        'slippage_rate': 0.001
    }))
    
    result = engine.run()
    print(result.report())
    
    return result


def example_6_compare_strategies():
    """
    示例 6：多策略比较
    """
    print("\n" + "="*80)
    print("示例 6：多策略比较")
    print("="*80)
    
    config = {
        'symbol': 'NVDA',
        'start_date': '2023-01-01',
        'end_date': '2024-01-01',
        'initial_capital': 100000,
        'timeframe': '1d'
    }
    
    # 定义多个策略
    strategies = [
        MAStrategy({'fast_period': 5, 'slow_period': 20}),
        RSIStrategy({'period': 14, 'oversold': 30, 'overbought': 70}),
        BollingerBandsStrategy({'period': 20, 'std_dev': 2.0}),
        MACDStrategy({'fast_period': 12, 'slow_period': 26, 'signal_period': 9}),
        KDJStrategy({'k_period': 9, 'd_period': 3})
    ]
    
    results = []
    
    for strategy in strategies:
        print(f"\n运行策略：{strategy.name}")
        engine = BacktestEngine(config)
        engine.set_data_adapter(MockDataAdapter(seed=555))
        engine.set_strategy(strategy)
        engine.set_executor(SimpleExecutor({
            'commission_rate': 0.001,
            'slippage_rate': 0.001
        }))
        
        result = engine.run()
        results.append(result)
    
    # 比较结果
    print("\n" + "="*80)
    print("策略比较结果")
    print("="*80)
    print(f"{'策略':<30} {'收益率':>12} {'夏普比率':>12} {'最大回撤':>12} {'胜率':>10}")
    print("-"*80)
    
    for result in results:
        analyzer = PerformanceAnalyzer(result)
        metrics = analyzer.calculate_all_metrics()
        print(f"{result.strategy_name:<30} {result.total_return:>11.2f}% "
              f"{result.sharpe_ratio:>12.2f} {result.max_drawdown:>11.2f}% "
              f"{result.win_rate:>9.2f}%")
    
    return results


def example_7_real_data():
    """
    示例 7：使用真实数据（如果安装了 yfinance）
    """
    print("\n" + "="*80)
    print("示例 7：真实数据回测（需要 yfinance）")
    print("="*80)
    
    try:
        config = {
            'symbol': 'AAPL',
            'start_date': '2023-01-01',
            'end_date': '2024-01-01',
            'initial_capital': 100000,
            'timeframe': '1d'
        }
        
        engine = BacktestEngine(config)
        engine.set_data_adapter(YFinanceAdapter())
        engine.set_strategy(MAStrategy({'fast_period': 5, 'slow_period': 20}))
        engine.set_executor(SimpleExecutor({
            'commission_rate': 0.001,
            'slippage_rate': 0.001
        }))
        
        result = engine.run()
        print(result.report())
        
        analyzer = PerformanceAnalyzer(result)
        print(analyzer.generate_report())
        
        return result
    
    except Exception as e:
        print(f"无法使用真实数据：{e}")
        print("请安装 yfinance: pip install yfinance")
        return None


def main():
    """
    主函数 - 运行所有示例
    """
    print("\n" + "="*80)
    print("通用回测系统 - 使用示例")
    print("="*80)
    
    # 运行示例
    examples = [
        example_1_basic_backtest,
        example_2_rsi_strategy,
        example_3_bollinger_bands,
        example_4_macd_strategy,
        example_5_kdj_strategy,
        example_6_compare_strategies,
        example_7_real_data
    ]
    
    results = []
    for example in examples:
        try:
            result = example()
            results.append(result)
        except Exception as e:
            print(f"\n示例 {example.__name__} 运行失败：{e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "="*80)
    print("所有示例运行完成！")
    print("="*80)


if __name__ == '__main__':
    main()
