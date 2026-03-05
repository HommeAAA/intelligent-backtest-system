from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
from datetime import datetime, timedelta
import random

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

def parse_query(query):
    lower_query = query.lower()
    params = {
        'symbol': 'AAPL',
        'strategy': 'MA',
        'startDate': '2023-01-01',
        'endDate': '2024-01-01',
        'initialCapital': 10000,
        'indicatorParams': {}
    }

    stock_symbols = {
        '苹果': 'AAPL',
        'aapl': 'AAPL',
        '阿里巴巴': 'BABA',
        'baba': 'BABA',
        '腾讯': '0700.HK',
        '微软': 'MSFT',
        'msft': 'MSFT',
        '谷歌': 'GOOGL',
        'googl': 'GOOGL',
        '特斯拉': 'TSLA',
        'tsla': 'TSLA'
    }

    for keyword, symbol in stock_symbols.items():
        if keyword in lower_query:
            params['symbol'] = symbol
            break

    if '均线' in lower_query or 'ma' in lower_query or '移动平均' in lower_query:
        params['strategy'] = 'MA'
        import re
        fast_match = re.search(r'短[期线]?(\d+)', lower_query) or re.search(r'快[期线]?(\d+)', lower_query) or re.search(r'ma(\d+)', lower_query)
        slow_match = re.search(r'长[期线]?(\d+)', lower_query) or re.search(r'慢[期线]?(\d+)', lower_query)
        
        params['indicatorParams']['fastPeriod'] = int(fast_match.group(1)) if fast_match else 5
        params['indicatorParams']['slowPeriod'] = int(slow_match.group(1)) if slow_match else 20

    if 'rsi' in lower_query or '相对强弱' in lower_query:
        params['strategy'] = 'RSI'
        import re
        rsi_match = re.search(r'rsi[_\s]?(\d+)', lower_query) or re.search(r'rsi(\d+)', lower_query)
        params['indicatorParams']['period'] = int(rsi_match.group(1)) if rsi_match else 14
        params['indicatorParams']['overbought'] = 70
        params['indicatorParams']['oversold'] = 30

    if '布林' in lower_query or 'bollinger' in lower_query or 'boll' in lower_query:
        params['strategy'] = 'BOLL'
        params['indicatorParams']['period'] = 20
        params['indicatorParams']['stdDev'] = 2

    import re
    date_patterns = [
        r'(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})',
        r'(\d{4})(\d{2})(\d{2})'
    ]

    dates = []
    for pattern in date_patterns:
        matches = re.finditer(pattern, lower_query)
        for match in matches:
            if len(match.groups()) >= 3:
                year = match.group(1)
                month = match.group(2).zfill(2)
                day = match.group(3).zfill(2)
                dates.append(f'{year}-{month}-{day}')

    if len(dates) >= 2:
        params['startDate'] = dates[0]
        params['endDate'] = dates[1]

    import re
    capital_match = re.search(r'(\d+)[万千]?', lower_query)
    if capital_match:
        amount = int(capital_match.group(1))
        if '万' in lower_query:
            amount *= 10000
        params['initialCapital'] = amount

    return params

def generate_mock_data(symbol, start_date, end_date):
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    data = []
    current_price = 100 + random.random() * 100
    
    current = start
    while current <= end:
        change = (random.random() - 0.48) * 5
        current_price = max(10, current_price + change)
        
        open_price = current_price + (random.random() - 0.5) * 3
        high_price = max(open_price, current_price) + random.random() * 2
        low_price = min(open_price, current_price) - random.random() * 2
        close_price = current_price
        volume = int(1000000 + random.random() * 5000000)
        
        data.append({
            'date': current.strftime('%Y-%m-%d'),
            'open': round(open_price, 2),
            'high': round(high_price, 2),
            'low': round(low_price, 2),
            'close': round(close_price, 2),
            'volume': volume
        })
        
        current += timedelta(days=1)
    
    return data

def calculate_ma(data, period):
    result = []
    for i in range(len(data)):
        if i < period - 1:
            result.append(None)
        else:
            total = sum(data[i - j]['close'] for j in range(period))
            result.append(total / period)
    return result

def calculate_rsi(data, period=14):
    result = []
    gains = []
    losses = []
    
    for i in range(1, len(data)):
        change = data[i]['close'] - data[i - 1]['close']
        gains.append(change if change > 0 else 0)
        losses.append(-change if change < 0 else 0)
    
    for i in range(len(data)):
        if i < period:
            result.append(None)
        else:
            avg_gain = sum(gains[i - j - 1] for j in range(period)) / period
            avg_loss = sum(losses[i - j - 1] for j in range(period)) / period
            
            rs = 100 if avg_loss == 0 else avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            result.append(rsi)
    
    return result

def calculate_boll(data, period=20, std_dev=2):
    middle = []
    upper = []
    lower = []
    
    for i in range(len(data)):
        if i < period - 1:
            middle.append(None)
            upper.append(None)
            lower.append(None)
        else:
            total = sum(data[i - j]['close'] for j in range(period))
            ma = total / period
            
            variance = sum((data[i - j]['close'] - ma) ** 2 for j in range(period)) / period
            std = variance ** 0.5
            
            middle.append(ma)
            upper.append(ma + std_dev * std)
            lower.append(ma - std_dev * std)
    
    return {'middle': middle, 'upper': upper, 'lower': lower}

def run_backtest(params):
    symbol = params['symbol']
    strategy = params['strategy']
    start_date = params['startDate']
    end_date = params['endDate']
    initial_capital = params['initialCapital']
    indicator_params = params['indicatorParams']
    
    price_data = generate_mock_data(symbol, start_date, end_date)
    trades = []
    capital = initial_capital
    position = 0
    entry_price = 0
    equity_curve = []
    
    signals = []
    
    if strategy == 'MA':
        fast_period = indicator_params.get('fastPeriod', 5)
        slow_period = indicator_params.get('slowPeriod', 20)
        fast_ma = calculate_ma(price_data, fast_period)
        slow_ma = calculate_ma(price_data, slow_period)
        
        for i in range(len(price_data)):
            if i < slow_period:
                signals.append(None)
                continue
            
            prev_fast = fast_ma[i - 1]
            prev_slow = slow_ma[i - 1]
            curr_fast = fast_ma[i]
            curr_slow = slow_ma[i]
            
            if prev_fast is not None and prev_slow is not None:
                if prev_fast <= prev_slow and curr_fast > curr_slow:
                    signals.append('BUY')
                elif prev_fast >= prev_slow and curr_fast < curr_slow:
                    signals.append('SELL')
                else:
                    signals.append(None)
            else:
                signals.append(None)
    
    elif strategy == 'RSI':
        period = indicator_params.get('period', 14)
        oversold = indicator_params.get('oversold', 30)
        overbought = indicator_params.get('overbought', 70)
        rsi = calculate_rsi(price_data, period)
        
        for i in range(len(price_data)):
            if rsi[i] is None or i == 0:
                signals.append(None)
                continue
            
            if rsi[i - 1] >= oversold and rsi[i] < oversold:
                signals.append('BUY')
            elif rsi[i - 1] <= overbought and rsi[i] > overbought:
                signals.append('SELL')
            else:
                signals.append(None)
    
    elif strategy == 'BOLL':
        period = indicator_params.get('period', 20)
        std_dev = indicator_params.get('stdDev', 2)
        boll = calculate_boll(price_data, period, std_dev)
        
        for i in range(len(price_data)):
            if boll['lower'][i] is None or i == 0:
                signals.append(None)
                continue
            
            price = price_data[i]['close']
            prev_price = price_data[i - 1]['close']
            
            if prev_price >= boll['lower'][i - 1] and price < boll['lower'][i]:
                signals.append('BUY')
            elif prev_price <= boll['upper'][i - 1] and price > boll['upper'][i]:
                signals.append('SELL')
            else:
                signals.append(None)
    
    for i in range(len(price_data)):
        signal = signals[i]
        price = price_data[i]['close']
        date = price_data[i]['date']
        
        if signal == 'BUY' and position == 0:
            shares = int(capital / price)
            if shares > 0:
                position = shares
                entry_price = price
                capital -= shares * price
                trades.append({
                    'date': date,
                    'type': 'BUY',
                    'price': price,
                    'shares': shares,
                    'value': shares * price
                })
        elif signal == 'SELL' and position > 0:
            proceeds = position * price
            profit = proceeds - (position * entry_price)
            capital += proceeds
            trades.append({
                'date': date,
                'type': 'SELL',
                'price': price,
                'shares': position,
                'value': proceeds,
                'profit': round(profit, 2)
            })
            position = 0
            entry_price = 0
        
        total_equity = capital + (position * price)
        equity_curve.append({
            'date': date,
            'equity': round(total_equity, 2)
        })
    
    if position > 0:
        last_price = price_data[-1]['close']
        proceeds = position * last_price
        profit = proceeds - (position * entry_price)
        capital += proceeds
        trades.append({
            'date': price_data[-1]['date'],
            'type': 'SELL (Final)',
            'price': last_price,
            'shares': position,
            'value': proceeds,
            'profit': round(profit, 2)
        })
    
    final_equity = capital
    total_return = ((final_equity - initial_capital) / initial_capital) * 100
    sell_trades = [t for t in trades if t['type'] in ('SELL', 'SELL (Final)')]
    winning_trades = sum(1 for t in sell_trades if t.get('profit', 0) > 0)
    win_rate = (winning_trades / len(sell_trades) * 100) if sell_trades else 0
    total_profit = sum(t.get('profit', 0) for t in sell_trades)
    
    return {
        'symbol': symbol,
        'strategy': strategy,
        'params': indicator_params,
        'startDate': start_date,
        'endDate': end_date,
        'initialCapital': initial_capital,
        'finalEquity': round(final_equity, 2),
        'totalReturn': round(total_return, 2),
        'totalProfit': round(total_profit, 2),
        'winRate': round(win_rate, 2),
        'totalTrades': len(trades),
        'trades': trades,
        'equityCurve': equity_curve,
        'priceData': price_data
    }

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'message': 'Backtest server is running'})

@app.route('/api/backtest', methods=['POST'])
def backtest():
    try:
        data = request.json
        query = data.get('query')
        
        if not query:
            return jsonify({'error': 'Query is required'}), 400
        
        parsed_params = parse_query(query)
        backtest_result = run_backtest(parsed_params)
        
        return jsonify({
            'success': True,
            'parsed': parsed_params,
            'result': backtest_result
        })
    except Exception as e:
        print(f'Backtest error: {e}')
        return jsonify({
            'success': False,
            'error': str(e) or 'Failed to run backtest'
        }), 500

if __name__ == '__main__':
    app.run(port=5000, debug=True)
