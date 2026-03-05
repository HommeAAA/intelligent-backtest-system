#!/usr/bin/env python3
import requests
import json

BASE_URL = 'http://127.0.0.1:5002'

test_query = '黄金，亚盘买入美盘卖出，从2025-01-01到2026-04-01，初始资金100万'

print('=' * 80)
print('完整系统测试')
print('=' * 80)

print(f'\n测试查询: {test_query}')
print('-' * 80)

try:
    print('1. 发送回测请求...')
    response = requests.post(
        f'{BASE_URL}/api/backtest',
        json={'query': test_query}
    )
    
    print(f'   响应状态码: {response.status_code}')
    
    if response.status_code == 200:
        data = response.json()
        
        if data.get('success'):
            print('   ✓ 请求成功！')
            
            parsed = data['parsed']
            result = data['result']
            
            print('\n2. 解析结果:')
            print(f'   标的: {parsed["symbol"]}')
            print(f'   策略: {parsed["strategy"]}')
            print(f'   时间范围: {parsed["startDate"]} ~ {parsed["endDate"]}')
            print(f'   初始资金: ¥{parsed["initialCapital"]:,}')
            
            print('\n3. 回测结果:')
            print(f'   最终权益: ¥{result["finalEquity"]:,}')
            print(f'   总收益率: {result["totalReturn"]}%')
            print(f'   总盈利: ¥{result["totalProfit"]:,}')
            print(f'   胜率: {result["winRate"]}%')
            print(f'   盈亏比: {result["profitLossRatio"]}')
            print(f'   平均盈利: ¥{result["avgWin"]:,}')
            print(f'   平均亏损: ¥{result["avgLoss"]:,}')
            print(f'   最大回撤: {result["maxDrawdown"]}%')
            print(f'   夏普比率: {result["sharpeRatio"]}')
            print(f'   索提诺比率: {result["sortinoRatio"]}')
            print(f'   交易次数: {result["totalTrades"]}')
            
            print('\n4. 前5笔交易:')
            for i, trade in enumerate(result['trades'][:5], 1):
                profit_text = f', 盈亏: ¥{trade["profit"]:.2f}' if 'profit' in trade else ''
                commission_text = f', 手续费: ¥{trade["commission"]:.2f}' if 'commission' in trade else ''
                print(f'   {i}. {trade["type"]} - {trade["date"]} @ ¥{trade["price"]:.2f}{profit_text}{commission_text}')
            
            print('\n' + '=' * 80)
            print('✅ 完整系统测试通过！')
            print('=' * 80)
            
        else:
            print(f'   ✗ 请求失败: {data.get("error")}')
    else:
        print(f'   ✗ HTTP错误: {response.status_code}')
        
except Exception as e:
    print(f'   ✗ 异常: {e}')
    import traceback
    traceback.print_exc()
