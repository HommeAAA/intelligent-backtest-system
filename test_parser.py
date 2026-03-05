#!/usr/bin/env python3
import requests
import sys
sys.path.insert(0, '/Users/homme/Documents/trae_projects/backtrace')
from app import parse_query

test_cases = [
    '黄金，亚盘买入美盘卖出',
    '黄金，亚盘欧盘策略',
    '黄金，亚盘买入，欧盘卖出',
    '回测黄金，亚盘买入欧盘卖出，从2025-01-01到2026-04-01，初始资金100万',
    '黄金，美盘，买入卖出',
    '黄金，亚市欧市策略',
    '黄金，亚洲欧洲，做多做空'
]

print('=' * 80)
print('自然语言解析器测试')
print('=' * 80)

all_passed = True

for i, query in enumerate(test_cases, 1):
    print(f'\n测试 {i}: {query}')
    print('-' * 80)
    
    try:
        result = parse_query(query)
        print(f'✓ 解析成功')
        print(f'  标的: {result["symbol"]}')
        print(f'  策略: {result["strategy"]}')
        print(f'  开始日期: {result["startDate"]}')
        print(f'  结束日期: {result["endDate"]}')
        print(f'  初始资金: ¥{result["initialCapital"]:,}')
        
        if result["strategy"] == 'ASIA_EUROPE' and result["symbol"] == 'GC=F':
            print('  ✓ 正确识别为亚盘欧盘黄金策略')
        else:
            print('  ✗ 策略识别错误！')
            all_passed = False
            
    except Exception as e:
        print(f'✗ 解析失败: {e}')
        all_passed = False

print('\n' + '=' * 80)
print('测试结果: ' + ('✅ 全部通过!' if all_passed else '❌ 存在失败'))
print('=' * 80)
