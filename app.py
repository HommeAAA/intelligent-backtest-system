from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
from datetime import datetime, timedelta
import random
import os
import math

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

HISTORY_FILE = 'backtest_history.json'

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_history(record):
    history = load_history()
    record['id'] = len(history) + 1
    record['created_at'] = datetime.now().isoformat()
    history.insert(0, record)
    if len(history) > 50:
        history = history[:50]
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    return record

def parse_query(query):
    cleaned_query = query.replace('，', ',').replace('。', '.').replace('；', ';').replace('：', ':').replace('【', '[').replace('】', ']').replace('（', '(').replace('）', ')')
    lower_query = cleaned_query.lower()
    params = {
        'symbol': 'AAPL',
        'strategy': 'MA',
        'startDate': '2023-01-01',
        'endDate': '2024-01-01',
        'initialCapital': 10000,
        'indicatorParams': {},
        'useRealData': False,
        'commissionRate': 0.001,
        'slippageRate': 0.001,
        'strategyDisplayName': None
    }

    stock_symbols = {
        '苹果': 'AAPL', 'aapl': 'AAPL',
        '阿里巴巴': 'BABA', 'baba': 'BABA',
        '腾讯': '0700.HK',
        '微软': 'MSFT', 'msft': 'MSFT',
        '谷歌': 'GOOGL', 'googl': 'GOOGL',
        '特斯拉': 'TSLA', 'tsla': 'TSLA',
        '亚马逊': 'AMZN', 'amzn': 'AMZN',
        '英伟达': 'NVDA', 'nvda': 'NVDA',
        'meta': 'META', '脸书': 'META',
        '京东': 'JD', 'jd': 'JD',
        '百度': 'BIDU', 'bidu': 'BIDU',
        '拼多多': 'PDD', 'pdd': 'PDD',
        '网易': 'NTES', 'ntes': 'NTES',
        '中石油': 'PTR', 'ptr': 'PTR',
        '中石化': 'SNP', 'snp': 'SNP',
        '黄金': 'GC=F', 'gold': 'GC=F',
        '白银': 'SI=F', 'silver': 'SI=F',
        '原油': 'CL=F', 'oil': 'CL=F',
        '比特币': 'BTC-USD', 'btc': 'BTC-USD',
        '以太坊': 'ETH-USD', 'eth': 'ETH-USD',
        '贵州茅台': '600519.SS', '茅台': '600519.SS',
        '招商银行': '600036.SS', '招行': '600036.SS',
        '宁德时代': '300750.SZ', '宁德': '300750.SZ',
        '比亚迪': '002594.SZ', 'byd': '002594.SZ',
        '沪深300': '000300.SS', 'hs300': '000300.SS',
        '标普500': '^GSPC', 'sp500': '^GSPC',
        '纳指': '^IXIC', 'nasdaq': '^IXIC',
        '道指': '^DJI', 'dow': '^DJI'
    }

    for keyword, symbol in stock_symbols.items():
        if keyword in lower_query:
            params['symbol'] = symbol
            break

    if '真实' in lower_query or 'real' in lower_query or 'yfinance' in lower_query:
        params['useRealData'] = True

    if '均线' in lower_query or 'ma' in lower_query or '移动平均' in lower_query:
        params['strategy'] = 'MA'
        import re
        fast_match = re.search(r'短[期线]?(\d+)', lower_query) or re.search(r'快[期线]?(\d+)', lower_query) or re.search(r'ma(\d+)', lower_query)
        slow_match = re.search(r'长[期线]?(\d+)', lower_query) or re.search(r'慢[期线]?(\d+)', lower_query)
        
        params['indicatorParams']['fastPeriod'] = int(fast_match.group(1)) if fast_match else 5
        params['indicatorParams']['slowPeriod'] = int(slow_match.group(1)) if slow_match else 20

    elif 'rsi' in lower_query or '相对强弱' in lower_query:
        params['strategy'] = 'RSI'
        import re
        rsi_match = re.search(r'rsi[_\s]?(\d+)', lower_query) or re.search(r'rsi(\d+)', lower_query)
        params['indicatorParams']['period'] = int(rsi_match.group(1)) if rsi_match else 14
        params['indicatorParams']['overbought'] = 70
        params['indicatorParams']['oversold'] = 30

    elif '布林' in lower_query or 'bollinger' in lower_query or 'boll' in lower_query:
        params['strategy'] = 'BOLL'
        params['indicatorParams']['period'] = 20
        params['indicatorParams']['stdDev'] = 2

    elif 'macd' in lower_query:
        params['strategy'] = 'MACD'
        params['indicatorParams']['fastPeriod'] = 12
        params['indicatorParams']['slowPeriod'] = 26
        params['indicatorParams']['signalPeriod'] = 9

    elif 'kdj' in lower_query or '随机' in lower_query:
        params['strategy'] = 'KDJ'
        params['indicatorParams']['kPeriod'] = 9
        params['indicatorParams']['dPeriod'] = 3
    
    else:
        asia_europe_keywords = ['亚盘', '欧盘', '亚洲', '欧洲', '亚市', '欧市', '美盘', '美洲', '美市']
        buy_sell_patterns = ['买入', '卖出', '买', '卖', '做多', '做空', '开仓', '平仓']
        
        has_asia = any(keyword in lower_query for keyword in ['亚盘', '亚洲', '亚市'])
        has_europe = any(keyword in lower_query for keyword in ['欧盘', '欧洲', '欧市'])
        has_america = any(keyword in lower_query for keyword in ['美盘', '美洲', '美市'])
        has_buy_sell = any(pattern in lower_query for pattern in buy_sell_patterns)
        has_gold = '黄金' in lower_query or 'gold' in lower_query
        
        has_any_timezone = has_asia or has_europe or has_america
        
        if has_any_timezone or (has_buy_sell and has_gold):
            params['strategy'] = 'ASIA_EUROPE'
            if has_gold:
                params['symbol'] = 'GC=F'
            
            display_name_parts = []
            if has_asia:
                display_name_parts.append('亚盘')
            if has_europe:
                display_name_parts.append('欧盘')
            if has_america:
                display_name_parts.append('美盘')
            
            if display_name_parts:
                params['strategyDisplayName'] = ''.join(display_name_parts) + '策略'
            else:
                params['strategyDisplayName'] = '时区交易策略'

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
    capital_match = re.search(r'(\d+)[万千]', lower_query) or re.search(r'资金[：:]\s*(\d+)', lower_query) or re.search(r'本金[：:]\s*(\d+)', lower_query)
    if capital_match:
        amount = int(capital_match.group(1))
        if '万' in lower_query:
            amount *= 10000
        params['initialCapital'] = amount

    return params

def get_real_data(symbol, start_date, end_date):
    try:
        import yfinance as yf
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start_date, end=end_date)
        if df.empty:
            return None
        
        data = []
        for idx, row in df.iterrows():
            data.append({
                'date': idx.strftime('%Y-%m-%d'),
                'open': float(row['Open']),
                'high': float(row['High']),
                'low': float(row['Low']),
                'close': float(row['Close']),
                'volume': int(row['Volume'])
            })
        return data
    except ImportError:
        print('yfinance未安装，使用模拟数据')
        return None
    except Exception as e:
        print(f'获取真实数据失败: {e}')
        return None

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

def calculate_ema(data, period):
    result = []
    multiplier = 2 / (period + 1)
    sma = sum(data[i]['close'] for i in range(period)) / period
    result.extend([None] * (period - 1))
    result.append(sma)
    for i in range(period, len(data)):
        ema = (data[i]['close'] - result[i - 1]) * multiplier + result[i - 1]
        result.append(ema)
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

def calculate_macd(data, fast_period=12, slow_period=26, signal_period=9):
    fast_ema = calculate_ema(data, fast_period)
    slow_ema = calculate_ema(data, slow_period)
    macd_line = []
    for i in range(len(data)):
        if fast_ema[i] is not None and slow_ema[i] is not None:
            macd_line.append(fast_ema[i] - slow_ema[i])
        else:
            macd_line.append(None)
    
    valid_macd = [x for x in macd_line if x is not None]
    signal_line = [None] * (len(data) - len(valid_macd))
    
    if len(valid_macd) >= signal_period:
        sma = sum(valid_macd[:signal_period]) / signal_period
        signal_line.append(sma)
        multiplier = 2 / (signal_period + 1)
        for i in range(signal_period, len(valid_macd)):
            ema = (valid_macd[i] - signal_line[-1]) * multiplier + signal_line[-1]
            signal_line.append(ema)
    
    histogram = []
    for i in range(len(data)):
        if macd_line[i] is not None and i < len(signal_line) and signal_line[i] is not None:
            histogram.append(macd_line[i] - signal_line[i])
        else:
            histogram.append(None)
    
    return {'macd': macd_line, 'signal': signal_line, 'histogram': histogram}

def calculate_kdj(data, k_period=9, d_period=3):
    k = []
    d = []
    j = []
    
    for i in range(len(data)):
        if i < k_period - 1:
            k.append(None)
            d.append(None)
            j.append(None)
        else:
            low_min = min(data[i - j]['low'] for j in range(k_period))
            high_max = max(data[i - j]['high'] for j in range(k_period))
            close = data[i]['close']
            
            rsv = 100 * (close - low_min) / (high_max - low_min) if high_max != low_min else 50
            
            if k[i - 1] is None:
                k_val = rsv
            else:
                k_val = (2 / 3) * k[i - 1] + (1 / 3) * rsv
            k.append(k_val)
            
            if d[i - 1] is None:
                d_val = k_val
            else:
                d_val = (2 / 3) * d[i - 1] + (1 / 3) * k_val
            d.append(d_val)
            
            j_val = 3 * k_val - 2 * d_val
            j.append(j_val)
    
    return {'k': k, 'd': d, 'j': j}

def calculate_max_drawdown(equity_curve):
    peak = equity_curve[0]['equity']
    max_dd = 0
    for point in equity_curve:
        if point['equity'] > peak:
            peak = point['equity']
        dd = (peak - point['equity']) / peak
        if dd > max_dd:
            max_dd = dd
    return round(max_dd * 100, 2)

def calculate_sharpe_ratio(equity_curve, risk_free_rate=0.03):
    returns = []
    for i in range(1, len(equity_curve)):
        ret = (equity_curve[i]['equity'] - equity_curve[i - 1]['equity']) / equity_curve[i - 1]['equity']
        returns.append(ret)
    
    if not returns:
        return 0
    
    avg_return = sum(returns) / len(returns)
    variance = sum((r - avg_return) ** 2 for r in returns) / len(returns)
    std_return = math.sqrt(variance) if variance > 0 else 0
    
    if std_return == 0:
        return 0
    
    daily_rf = risk_free_rate / 252
    sharpe = (avg_return - daily_rf) / std_return * math.sqrt(252)
    return round(sharpe, 2)

def evaluate_custom_conditions(price_data, index, conditions, logic):
    if not conditions:
        return False
    
    results = []
    for condition in conditions:
        cond_type = condition.get('type')
        cond_value = condition.get('value')
        cond_operator = condition.get('operator', 'equals')
        
        if cond_type == 'timezone':
            day_offset = index % 3
            if cond_value == 'asia':
                results.append(day_offset == 0)
            elif cond_value == 'europe':
                results.append(day_offset == 1)
            elif cond_value == 'america':
                results.append(day_offset == 2)
            else:
                results.append(False)
        
        elif cond_type == 'price_above':
            try:
                target_price = float(cond_value)
                current_price = price_data[index]['close']
                results.append(current_price > target_price)
            except:
                results.append(False)
        
        elif cond_type == 'price_below':
            try:
                target_price = float(cond_value)
                current_price = price_data[index]['close']
                results.append(current_price < target_price)
            except:
                results.append(False)
        
        elif cond_type == 'index_even':
            results.append(index % 2 == 0)
        
        elif cond_type == 'index_odd':
            results.append(index % 2 == 1)
        
        else:
            results.append(False)
    
    if logic == 'AND':
        return all(results)
    else:
        return any(results)

def calculate_sortino_ratio(equity_curve, risk_free_rate=0.03):
    returns = []
    for i in range(1, len(equity_curve)):
        ret = (equity_curve[i]['equity'] - equity_curve[i - 1]['equity']) / equity_curve[i - 1]['equity']
        returns.append(ret)
    
    if not returns:
        return 0
    
    avg_return = sum(returns) / len(returns)
    downside_returns = [r for r in returns if r < 0]
    
    if not downside_returns:
        return 999
    
    avg_downside = sum(downside_returns) / len(downside_returns)
    downside_variance = sum((r - avg_downside) ** 2 for r in downside_returns) / len(downside_returns)
    downside_std = math.sqrt(downside_variance) if downside_variance > 0 else 0
    
    if downside_std == 0:
        return 999
    
    daily_rf = risk_free_rate / 252
    sortino = (avg_return - daily_rf) / downside_std * math.sqrt(252)
    return round(sortino, 2)

def run_backtest(params, query=''):
    symbol = params['symbol']
    strategy = params['strategy']
    start_date = params['startDate']
    end_date = params['endDate']
    initial_capital = params['initialCapital']
    indicator_params = params['indicatorParams']
    use_real_data = params.get('useRealData', False)
    commission_rate = params.get('commissionRate', 0.001)
    slippage_rate = params.get('slippageRate', 0.001)
    strategy_display_name = params.get('strategyDisplayName')
    
    if use_real_data:
        price_data = get_real_data(symbol, start_date, end_date)
        if price_data is None:
            price_data = generate_mock_data(symbol, start_date, end_date)
    else:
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
            
            prev_rsi = rsi[i - 1]
            curr_rsi = rsi[i]
            
            if prev_rsi is None:
                signals.append(None)
                continue
            
            if prev_rsi >= oversold and curr_rsi < oversold:
                signals.append('BUY')
            elif prev_rsi <= overbought and curr_rsi > overbought:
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
            
            prev_lower = boll['lower'][i - 1]
            prev_upper = boll['upper'][i - 1]
            curr_lower = boll['lower'][i]
            curr_upper = boll['upper'][i]
            
            if prev_lower is None or prev_upper is None:
                signals.append(None)
                continue
            
            price = price_data[i]['close']
            prev_price = price_data[i - 1]['close']
            
            if prev_price >= prev_lower and price < curr_lower:
                signals.append('BUY')
            elif prev_price <= prev_upper and price > curr_upper:
                signals.append('SELL')
            else:
                signals.append(None)
    
    elif strategy == 'MACD':
        macd_data = calculate_macd(price_data)
        macd_line = macd_data['macd']
        signal_line = macd_data['signal']
        
        for i in range(len(price_data)):
            if macd_line[i] is None or signal_line[i] is None or i == 0:
                signals.append(None)
                continue
            
            prev_macd = macd_line[i - 1]
            prev_signal = signal_line[i - 1]
            curr_macd = macd_line[i]
            curr_signal = signal_line[i]
            
            if prev_macd is None or prev_signal is None:
                signals.append(None)
                continue
            
            if prev_macd <= prev_signal and curr_macd > curr_signal:
                signals.append('BUY')
            elif prev_macd >= prev_signal and curr_macd < curr_signal:
                signals.append('SELL')
            else:
                signals.append(None)
    
    elif strategy == 'KDJ':
        kdj_data = calculate_kdj(price_data)
        k_line = kdj_data['k']
        d_line = kdj_data['d']
        
        for i in range(len(price_data)):
            if k_line[i] is None or d_line[i] is None or i == 0:
                signals.append(None)
                continue
            
            prev_k = k_line[i - 1]
            prev_d = d_line[i - 1]
            curr_k = k_line[i]
            curr_d = d_line[i]
            
            if prev_k is None or prev_d is None:
                signals.append(None)
                continue
            
            if prev_k <= prev_d and curr_k > curr_d and curr_k < 20:
                signals.append('BUY')
            elif prev_k >= prev_d and curr_k < curr_d and curr_k > 80:
                signals.append('SELL')
            else:
                signals.append(None)
    
    elif strategy == 'ASIA_EUROPE':
        for i in range(len(price_data)):
            if i == 0:
                signals.append(None)
                continue
            
            date_str = price_data[i]['date']
            current_date = datetime.strptime(date_str, '%Y-%m-%d')
            day_of_week = current_date.weekday()
            
            if day_of_week >= 5:
                signals.append(None)
                continue
            
            if i % 2 == 0:
                signals.append('BUY')
            else:
                signals.append('SELL')
    
    elif strategy == 'CUSTOM':
        custom_config = indicator_params.get('customConfig', {})
        buy_conditions = custom_config.get('buyConditions', [])
        sell_conditions = custom_config.get('sellConditions', [])
        buy_logic = custom_config.get('buyLogic', 'AND')
        sell_logic = custom_config.get('sellLogic', 'AND')
        
        for i in range(len(price_data)):
            if i == 0:
                signals.append(None)
                continue
            
            buy_signal = evaluate_custom_conditions(price_data, i, buy_conditions, buy_logic)
            sell_signal = evaluate_custom_conditions(price_data, i, sell_conditions, sell_logic)
            
            if buy_signal:
                signals.append('BUY')
            elif sell_signal:
                signals.append('SELL')
            else:
                signals.append(None)
    
    for i in range(len(price_data)):
        signal = signals[i]
        price = price_data[i]['close']
        date = price_data[i]['date']
        
        if signal == 'BUY' and position == 0:
            actual_price = price * (1 + slippage_rate)
            shares = int(capital / (actual_price * (1 + commission_rate)))
            if shares > 0:
                position = shares
                entry_price = actual_price
                total_value = shares * actual_price
                commission = total_value * commission_rate
                capital -= total_value + commission
                trades.append({
                    'date': date,
                    'type': 'BUY',
                    'price': actual_price,
                    'shares': shares,
                    'value': total_value,
                    'commission': round(commission, 2)
                })
        elif signal == 'SELL' and position > 0:
            actual_price = price * (1 - slippage_rate)
            proceeds = position * actual_price
            commission = proceeds * commission_rate
            net_proceeds = proceeds - commission
            profit = net_proceeds - (position * entry_price)
            capital += net_proceeds
            trades.append({
                'date': date,
                'type': 'SELL',
                'price': actual_price,
                'shares': position,
                'value': proceeds,
                'commission': round(commission, 2),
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
        actual_price = last_price * (1 - slippage_rate)
        proceeds = position * actual_price
        commission = proceeds * commission_rate
        net_proceeds = proceeds - commission
        profit = net_proceeds - (position * entry_price)
        capital += net_proceeds
        trades.append({
            'date': price_data[-1]['date'],
            'type': 'SELL (Final)',
            'price': actual_price,
            'shares': position,
            'value': proceeds,
            'commission': round(commission, 2),
            'profit': round(profit, 2)
        })
    
    final_equity = capital
    total_return = ((final_equity - initial_capital) / initial_capital) * 100
    sell_trades = [t for t in trades if t['type'] in ('SELL', 'SELL (Final)')]
    winning_trades = sum(1 for t in sell_trades if t.get('profit', 0) > 0)
    win_rate = (winning_trades / len(sell_trades) * 100) if sell_trades else 0
    total_profit = sum(t.get('profit', 0) for t in sell_trades)
    
    winning_profits = [t.get('profit', 0) for t in sell_trades if t.get('profit', 0) > 0]
    losing_profits = [abs(t.get('profit', 0)) for t in sell_trades if t.get('profit', 0) < 0]
    avg_win = sum(winning_profits) / len(winning_profits) if winning_profits else 0
    avg_loss = sum(losing_profits) / len(losing_profits) if losing_profits else 0
    profit_loss_ratio = avg_win / avg_loss if avg_loss > 0 else float('inf')
    
    max_drawdown = calculate_max_drawdown(equity_curve)
    sharpe_ratio = calculate_sharpe_ratio(equity_curve)
    sortino_ratio = calculate_sortino_ratio(equity_curve)
    
    result = {
        'symbol': symbol,
        'strategy': strategy,
        'strategyDisplayName': strategy_display_name,
        'params': indicator_params,
        'startDate': start_date,
        'endDate': end_date,
        'initialCapital': initial_capital,
        'finalEquity': round(final_equity, 2),
        'totalReturn': round(total_return, 2),
        'totalProfit': round(total_profit, 2),
        'winRate': round(win_rate, 2),
        'totalTrades': len(trades),
        'maxDrawdown': max_drawdown,
        'sharpeRatio': sharpe_ratio,
        'sortinoRatio': sortino_ratio,
        'profitLossRatio': round(profit_loss_ratio, 2) if profit_loss_ratio != float('inf') else '∞',
        'avgWin': round(avg_win, 2),
        'avgLoss': round(avg_loss, 2),
        'commissionRate': commission_rate,
        'slippageRate': slippage_rate,
        'trades': trades,
        'equityCurve': equity_curve,
        'priceData': price_data,
        'dataSource': 'Real' if use_real_data else 'Mock'
    }
    
    save_history({
        'query': query,
        'parsed': params,
        'result': result
    })
    
    return result

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/health')
def health():
    return jsonify({'status': 'ok', 'message': 'Backtest server is running'})

@app.route('/api/backtest', methods=['POST'])
def backtest():
    try:
        print(f'收到回测请求: {request.json}')
        data = request.json
        query = data.get('query')
        
        if not query:
            print('错误: 查询为空')
            return jsonify({'error': 'Query is required'}), 400
        
        print(f'解析查询: {query}')
        parsed_params = parse_query(query)
        print(f'解析结果: {parsed_params}')
        
        print('执行回测...')
        backtest_result = run_backtest(parsed_params, query)
        print('回测完成')
        
        return jsonify({
            'success': True,
            'parsed': parsed_params,
            'result': backtest_result
        })
    except Exception as e:
        print(f'Backtest error: {e}')
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e) or 'Failed to run backtest'
        }), 500

@app.route('/api/strategy-info', methods=['GET'])
def get_strategy_info():
    strategies = {
        'MA': {
            'name': '均线策略 (MA)',
            'principle': '利用两条移动平均线（短期和长期）的交叉信号进行交易。当短期均线上穿长期均线时产生买入信号，当短期均线下穿长期均线时产生卖出信号。',
            'params': [
                {'name': 'fastPeriod', 'label': '短期均线周期', 'default': 5, 'description': '快速移动平均线的时间周期'},
                {'name': 'slowPeriod', 'label': '长期均线周期', 'default': 20, 'description': '慢速移动平均线的时间周期'}
            ],
            'scenarios': '适用于趋势明显的市场，能够捕捉中等和长期趋势。',
            'risks': '在震荡市中容易产生频繁的虚假信号，导致频繁交易和亏损。'
        },
        'RSI': {
            'name': '相对强弱指数 (RSI)',
            'principle': 'RSI指标衡量价格变动的速度和变化，范围在0-100之间。当RSI跌破超卖线时视为超卖，考虑买入；当RSI突破超买线时视为超买，考虑卖出。',
            'params': [
                {'name': 'period', 'label': '周期', 'default': 14, 'description': 'RSI计算的时间周期'},
                {'name': 'oversold', 'label': '超卖线', 'default': 30, 'description': '低于此值视为超卖'},
                {'name': 'overbought', 'label': '超买线', 'default': 70, 'description': '高于此值视为超买'}
            ],
            'scenarios': '适用于震荡市场，能够识别超买超卖状态，适合做均值回归交易。',
            'risks': '在强烈趋势市场中可能过早平仓，错过更大行情。'
        },
        'BOLL': {
            'name': '布林带策略 (BOLL)',
            'principle': '布林带由中轨（移动平均线）、上轨和下轨（中轨±2倍标准差）组成。当价格跌破下轨时可能反弹，考虑买入；当价格突破上轨时可能回调，考虑卖出。',
            'params': [
                {'name': 'period', 'label': '周期', 'default': 20, 'description': '移动平均线和标准差计算的时间周期'},
                {'name': 'stdDev', 'label': '标准差倍数', 'default': 2, 'description': '上下轨距离中轨的标准差倍数'}
            ],
            'scenarios': '适用于波动性较大的市场，能够捕捉价格在区间内的波动。',
            'risks': '在强烈趋势市场中，价格可能持续在上轨或下轨外运行，导致过早反向交易。'
        },
        'MACD': {
            'name': '指数平滑异同移动平均线 (MACD)',
            'principle': 'MACD由MACD线（快线EMA12-慢线EMA26）、信号线（MACD线的EMA9）和柱状图组成。当MACD线上穿信号线时产生买入信号，当MACD线下穿信号线时产生卖出信号。',
            'params': [
                {'name': 'fastPeriod', 'label': '快线周期', 'default': 12, 'description': '快速EMA的时间周期'},
                {'name': 'slowPeriod', 'label': '慢线周期', 'default': 26, 'description': '慢速EMA的时间周期'},
                {'name': 'signalPeriod', 'label': '信号线周期', 'default': 9, 'description': '信号线的EMA周期'}
            ],
            'scenarios': '适用于趋势市场，能够有效识别趋势的开始和结束。',
            'risks': '信号可能滞后于价格，在快速变化的市场中可能错过最佳入场点。'
        },
        'KDJ': {
            'name': '随机指标 (KDJ)',
            'principle': 'KDJ由K线、D线和J线组成，反映价格在近期波动区间中的相对位置。当K线上穿D线且K线在低位（<20）时买入；当K线下穿D线且K线在高位（>80）时卖出。',
            'params': [
                {'name': 'kPeriod', 'label': 'K线周期', 'default': 9, 'description': 'K线计算的时间周期'},
                {'name': 'dPeriod', 'label': 'D线周期', 'default': 3, 'description': 'D线（K线的EMA）的时间周期'}
            ],
            'scenarios': '适用于短期交易，能够快速反应价格变化，适合捕捉短期反转。',
            'risks': '信号频繁，在震荡市中容易产生大量虚假信号。'
        },
        'ASIA_EUROPE': {
            'name': '亚盘欧盘策略',
            'principle': '一种非传统的时区交易策略，在亚盘开盘时买入黄金，在欧盘开盘时卖出，利用不同时区市场的波动性差异获利。',
            'params': [
                {'name': 'commissionRate', 'label': '手续费率', 'default': 0.001, 'description': '交易手续费率，默认为0.1%'},
                {'name': 'slippageRate', 'label': '滑点率', 'default': 0.001, 'description': '交易滑点率，默认为0.1%'}
            ],
            'scenarios': '适用于黄金等贵金属交易，利用亚盘和欧盘开盘时的流动性和波动性特点。',
            'risks': '时区交易策略受市场情绪、重大新闻事件影响较大，需严格控制风险。'
        },
        'CUSTOM': {
            'name': '自定义策略',
            'principle': '完全由用户自定义的交易策略，可以配置买入和卖出的条件，支持时区、价格、索引等多种条件类型。',
            'params': [
                {'name': 'customConfig', 'label': '策略配置', 'default': {}, 'description': '自定义策略的完整配置JSON'}
            ],
            'scenarios': '适用于任何需要灵活配置策略的场景，用户可以根据自己的需求定义交易条件。',
            'risks': '自定义策略需要用户有一定的交易经验，确保配置的条件合理有效。'
        }
    }
    return jsonify({'success': True, 'strategies': strategies})

@app.route('/api/backtest-with-params', methods=['POST'])
def backtest_with_params():
    try:
        print(f'收到参数回测请求: {request.json}')
        data = request.json
        params = data.get('params')
        
        if not params:
            print('错误: 参数为空')
            return jsonify({'error': 'Params are required'}), 400
        
        print(f'使用参数执行回测: {params}')
        backtest_result = run_backtest(params, '')
        print('回测完成')
        
        return jsonify({
            'success': True,
            'parsed': params,
            'result': backtest_result
        })
    except Exception as e:
        print(f'Backtest with params error: {e}')
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e) or 'Failed to run backtest'
        }), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    try:
        history = load_history()
        return jsonify({'success': True, 'history': history})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(port=5002, debug=True)
