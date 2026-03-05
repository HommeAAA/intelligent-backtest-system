#!/usr/bin/env python3
import requests
import json

BASE_URL = 'http://127.0.0.1:5002'

def test_asia_europe_strategy():
    print('Testing Asia-Europe Strategy...')
    
    params = {
        'symbol': 'GC=F',
        'strategy': 'ASIA_EUROPE',
        'startDate': '2025-01-01',
        'endDate': '2026-04-01',
        'initialCapital': 1000000,
        'indicatorParams': {},
        'useRealData': False,
        'commissionRate': 0.001,
        'slippageRate': 0.001
    }
    
    response = requests.post(
        f'{BASE_URL}/api/backtest-with-params',
        json={'params': params}
    )
    
    print(f'Status Code: {response.status_code}')
    result = response.json()
    
    if result.get('success'):
        print('\n=== Backtest Results ===')
        backtest_result = result['result']
        print(f'Symbol: {backtest_result["symbol"]}')
        print(f'Strategy: {backtest_result["strategy"]}')
        print(f'Initial Capital: ¥{backtest_result["initialCapital"]:,}')
        print(f'Final Equity: ¥{backtest_result["finalEquity"]:,}')
        print(f'Total Return: {backtest_result["totalReturn"]}%')
        print(f'Total Profit: ¥{backtest_result["totalProfit"]:,}')
        print(f'Win Rate: {backtest_result["winRate"]}%')
        print(f'Total Trades: {backtest_result["totalTrades"]}')
        print(f'Max Drawdown: {backtest_result["maxDrawdown"]}%')
        print(f'Sharpe Ratio: {backtest_result["sharpeRatio"]}')
        print(f'Sortino Ratio: {backtest_result["sortinoRatio"]}')
        print(f'Profit/Loss Ratio: {backtest_result["profitLossRatio"]}')
        print(f'Avg Win: ¥{backtest_result["avgWin"]:,}')
        print(f'Avg Loss: ¥{backtest_result["avgLoss"]:,}')
        print(f'Commission Rate: {backtest_result["commissionRate"]*100}%')
        print(f'Slippage Rate: {backtest_result["slippageRate"]*100}%')
        
        print(f'\n=== Recent Trades (First 5) ===')
        for i, trade in enumerate(backtest_result['trades'][:5], 1):
            print(f'{i}. {trade["type"]} - {trade["date"]} @ ${trade["price"]:.2f}, Shares: {trade["shares"]}, Value: ${trade["value"]:.2f}, Profit: ${trade.get("profit", "N/A")}')
        
        print('\n✅ Test PASSED!')
        return True
    else:
        print(f'\n❌ Test FAILED: {result.get("error")}')
        return False

def test_strategy_info():
    print('\n\nTesting Strategy Info API...')
    response = requests.get(f'{BASE_URL}/api/strategy-info')
    result = response.json()
    
    if result.get('success'):
        strategies = result['strategies']
        print(f'Available strategies: {list(strategies.keys())}')
        
        if 'ASIA_EUROPE' in strategies:
            print('\n=== Asia-Europe Strategy Info ===')
            asia_europe = strategies['ASIA_EUROPE']
            print(f'Name: {asia_europe["name"]}')
            print(f'Principle: {asia_europe["principle"]}')
            print(f'Scenarios: {asia_europe["scenarios"]}')
            print(f'Risks: {asia_europe["risks"]}')
            print('\n✅ Strategy info test PASSED!')
            return True
        else:
            print('\n❌ ASIA_EUROPE strategy not found!')
            return False
    else:
        print(f'\n❌ Strategy info test FAILED: {result.get("error")}')
        return False

if __name__ == '__main__':
    try:
        print('=' * 60)
        print('Backtest System Test Suite')
        print('=' * 60)
        
        # First test the strategy info
        info_ok = test_strategy_info()
        
        # Then test the backtest
        backtest_ok = test_asia_europe_strategy()
        
        print('\n' + '=' * 60)
        print('SUMMARY:')
        print(f'Strategy Info Test: {"✅ PASSED" if info_ok else "❌ FAILED"}')
        print(f'Backtest Test: {"✅ PASSED" if backtest_ok else "❌ FAILED"}')
        print('=' * 60)
        
    except Exception as e:
        print(f'\n❌ Test failed with exception: {e}')
        import traceback
        traceback.print_exc()
