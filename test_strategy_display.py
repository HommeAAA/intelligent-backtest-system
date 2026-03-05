#!/usr/bin/env python3
import requests
import json

BASE_URL = 'http://127.0.0.1:5002'

test_cases = [
    '黄金，亚盘买入美盘卖出',
    '黄金，亚盘欧盘策略',
    '黄金，美盘策略',
    '黄金，亚盘买入，欧盘卖出',
    '黄金，亚市美市',
    '黄金，美洲欧洲'
]

print('=' * 80)
print('策略显示名称测试')
print('=' * 80)

for i, query in enumerate(test_cases, 1):
    print(f'\n测试 {i}: {query}')
    print('-' * 80)
    
    try:
        response = requests.post(
            f'{BASE_URL}/api/backtest',
            json={'query': query}
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('success'):
                parsed = data['parsed']
                result = data['result']
                
                print(f'✓ 解析成功')
                print(f'  内部策略名: {parsed["strategy"]}')
                print(f'  显示策略名: {parsed.get("strategyDisplayName", "N/A")}')
                print(f'  回测结果策略名: {result.get("strategyDisplayName", "N/A")}')
                
                if parsed.get('strategyDisplayName'):
                    print('  ✓ 策略显示名称正确设置')
                else:
                    print('  ✗ 策略显示名称未设置')
            else:
                print(f'✗ 请求失败: {data.get("error")}')
        else:
            print(f'✗ HTTP错误: {response.status_code}')
            
    except Exception as e:
        print(f'✗ 异常: {e}')
        import traceback
        traceback.print_exc()

print('\n' + '=' * 80)
print('测试完成！')
print('=' * 80)
