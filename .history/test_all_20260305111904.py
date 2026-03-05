#!/usr/bin/env python3
import requests
import json

base_url = 'http://127.0.0.1:5001'

print('=== 开始全面测试 ===\n')

# 测试1: 健康检查
print('1. 测试健康检查API...')
try:
    response = requests.get(f'{base_url}/api/health')
    result = response.json()
    print(f'   响应: {result}')
    print('   ✅ 健康检查通过\n')
except Exception as e:
    print(f'   ❌ 健康检查失败: {e}\n')

# 测试2: 所有策略
test_cases = [
    ('MA策略', '回测苹果股票，使用均线策略，从2023-01-01到2024-01-01，初始资金10万'),
    ('RSI策略', '回测特斯拉股票，使用RSI策略，从2023-01-01到2024-01-01，初始资金5万'),
    ('BOLL策略', '回测微软股票，使用布林带策略，从2023-01-01到2024-01-01，初始资金20万'),
    ('MACD策略', '回测谷歌股票，使用MACD策略，从2023-01-01到2024-01-01，初始资金10万'),
    ('KDJ策略', '回测亚马逊股票，使用KDJ策略，从2023-01-01到2024-01-01，初始资金5万'),
]

for name, query in test_cases:
    print(f'2. 测试{name}...')
    try:
        response = requests.post(f'{base_url}/api/backtest', json={'query': query}, timeout=30)
        result = response.json()
        if result.get('success'):
            print(f'   ✅ {name}测试成功')
            print(f'   收益率: {result[\"result\"][\"totalReturn\"]%')
            print(f'   夏普比率: {result[\"result\"][\"sharpeRatio\"]}\n')
        else:
            print(f'   ❌ {name}测试失败: {result.get(\"error\")}\n')
    except Exception as e:
        print(f'   ❌ {name}测试异常: {e}\n')

# 测试3: 历史记录
print('3. 测试历史记录API...')
try:
    response = requests.get(f'{base_url}/api/history')
    result = response.json()
    if result.get('success'):
        print(f'   ✅ 历史记录获取成功')
        print(f'   共 {len(result.get(\"history\", []))} 条记录\n')
    else:
        print(f'   ❌ 历史记录获取失败: {result.get(\"error\")}\n')
except Exception as e:
    print(f'   ❌ 历史记录测试异常: {e}\n')

print('=== 测试完成 ===')
