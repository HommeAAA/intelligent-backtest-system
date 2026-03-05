#!/usr/bin/env python3
import requests
import json

BASE_URL = 'http://127.0.0.1:5002'

print('=' * 80)
print('自定义策略测试')
print('=' * 80)

# 测试1: 亚盘买入，欧盘卖出（类似ASIA_EUROPE策略）
print('\n测试1: 自定义时区策略 - 亚盘买入，欧盘卖出')
print('-' * 80)

custom_config_1 = {
    'strategyName': '亚盘欧盘策略',
    'buyConditions': [
        {'type': 'timezone', 'value': 'asia', 'operator': 'equals'}
    ],
    'buyLogic': 'AND',
    'sellConditions': [
        {'type': 'timezone', 'value': 'europe', 'operator': 'equals'}
    ],
    'sellLogic': 'AND'
}

params_1 = {
    'symbol': 'GC=F',
    'strategy': 'CUSTOM',
    'startDate': '2025-01-01',
    'endDate': '2026-04-01',
    'initialCapital': 1000000,
    'indicatorParams': {
        'customConfig': custom_config_1
    },
    'useRealData': False,
    'commissionRate': 0.001,
    'slippageRate': 0.001,
    'strategyDisplayName': '自定义时区策略'
}

try:
    response = requests.post(
        f'{BASE_URL}/api/backtest-with-params',
        json={'params': params_1}
    )
    
    if response.status_code == 200:
        data = response.json()
        if data.get('success'):
            result = data['result']
            print('✓ 自定义策略测试成功！')
            print(f'  最终权益: ¥{result["finalEquity"]:,}')
            print(f'  总收益率: {result["totalReturn"]}%')
            print(f'  胜率: {result["winRate"]}%')
            print(f'  交易次数: {result["totalTrades"]}')
        else:
            print(f'✗ 请求失败: {data.get("error")}')
    else:
        print(f'✗ HTTP错误: {response.status_code}')
except Exception as e:
    print(f'✗ 异常: {e}')
    import traceback
    traceback.print_exc()

# 测试2: 索引奇偶策略（偶数天买入，奇数天卖出）
print('\n\n测试2: 自定义索引策略 - 偶数天买入，奇数天卖出')
print('-' * 80)

custom_config_2 = {
    'strategyName': '索引奇偶策略',
    'buyConditions': [
        {'type': 'index_even', 'value': '', 'operator': 'equals'}
    ],
    'buyLogic': 'AND',
    'sellConditions': [
        {'type': 'index_odd', 'value': '', 'operator': 'equals'}
    ],
    'sellLogic': 'AND'
}

params_2 = {
    'symbol': 'GC=F',
    'strategy': 'CUSTOM',
    'startDate': '2025-01-01',
    'endDate': '2026-04-01',
    'initialCapital': 1000000,
    'indicatorParams': {
        'customConfig': custom_config_2
    },
    'useRealData': False,
    'commissionRate': 0.001,
    'slippageRate': 0.001,
    'strategyDisplayName': '索引奇偶策略'
}

try:
    response = requests.post(
        f'{BASE_URL}/api/backtest-with-params',
        json={'params': params_2}
    )
    
    if response.status_code == 200:
        data = response.json()
        if data.get('success'):
            result = data['result']
            print('✓ 自定义索引策略测试成功！')
            print(f'  最终权益: ¥{result["finalEquity"]:,}')
            print(f'  总收益率: {result["totalReturn"]}%')
            print(f'  胜率: {result["winRate"]}%')
            print(f'  交易次数: {result["totalTrades"]}')
        else:
            print(f'✗ 请求失败: {data.get("error")}')
    else:
        print(f'✗ HTTP错误: {response.status_code}')
except Exception as e:
    print(f'✗ 异常: {e}')
    import traceback
    traceback.print_exc()

print('\n' + '=' * 80)
print('自定义策略测试完成！')
print('=' * 80)
