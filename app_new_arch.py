"""
智能标的回测系统 - 集成新架构版本

这个版本保留了原有的 NLP 解析功能，
但使用新架构的回测引擎来执行回测
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import os
import sys

# 导入集成层
from integration import run_backtest_with_new_arch
from integration.adapter import BacktestAdapter

# 保留原有的 NLP 解析功能
from app import parse_query, load_history, save_history

app = Flask(__name__, static_folder='static', static_url_path='')
CORS(app)

HISTORY_FILE = 'backtest_history.json'


@app.route('/')
def index():
    """返回前端页面"""
    return send_from_directory('static', 'index.html')


@app.route('/api/health')
def health():
    """健康检查"""
    return jsonify({'status': 'ok', 'message': 'Backtest server is running with new architecture'})


@app.route('/api/backtest', methods=['POST'])
def backtest():
    """
    回测接口 - 使用新架构
    
    接收自然语言查询，解析后使用新架构执行回测
    """
    try:
        print(f'收到回测请求：{request.json}')
        data = request.json
        query = data.get('query')
        
        if not query:
            print('错误：查询为空')
            return jsonify({'error': 'Query is required'}), 400
        
        print(f'解析查询：{query}')
        
        # 使用原有 NLP 解析器解析查询
        parsed_params = parse_query(query)
        print(f'解析结果：{parsed_params}')
        
        print('使用新架构执行回测...')
        
        # 使用新架构执行回测
        backtest_result = run_backtest_with_new_arch(parsed_params, query)
        
        print('回测完成')
        
        # 保存历史记录
        save_history({
            'query': query,
            'parsed': parsed_params,
            'result': backtest_result
        })
        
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


@app.route('/api/backtest-with-params', methods=['POST'])
def backtest_with_params():
    """
    参数化回测接口 - 使用新架构
    
    直接接收参数执行回测
    """
    try:
        print(f'收到参数化回测请求：{request.json}')
        data = request.json
        params = data.get('params', {})
        
        # 转换为旧格式
        old_format_params = {
            'symbol': params.get('symbol', 'AAPL'),
            'strategy': params.get('strategy', 'MA'),
            'startDate': params.get('startDate', '2023-01-01'),
            'endDate': params.get('endDate', '2024-01-01'),
            'initialCapital': params.get('initialCapital', 10000),
            'indicatorParams': params.get('indicatorParams', {}),
            'useRealData': params.get('useRealData', False),
            'commissionRate': params.get('commissionRate', 0.001),
            'slippageRate': params.get('slippageRate', 0.001)
        }
        
        # 使用新架构执行回测
        backtest_result = run_backtest_with_new_arch(old_format_params, f"参数化回测：{params.get('symbol', 'AAPL')}")
        
        return jsonify({
            'success': True,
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
    """获取策略信息"""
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
            'principle': 'RSI 指标衡量价格变动的速度和变化，范围在 0-100 之间。当 RSI 跌破超卖线时视为超卖，考虑买入；当 RSI 突破超买线时视为超买，考虑卖出。',
            'params': [
                {'name': 'period', 'label': '周期', 'default': 14, 'description': 'RSI 计算的时间周期'},
                {'name': 'oversold', 'label': '超卖线', 'default': 30, 'description': '低于此值视为超卖'},
                {'name': 'overbought', 'label': '超买线', 'default': 70, 'description': '高于此值视为超买'}
            ],
            'scenarios': '适用于震荡市场，能够识别超买超卖状态，适合做均值回归交易。',
            'risks': '在强烈趋势市场中可能过早平仓，错过更大行情。'
        },
        'BOLL': {
            'name': '布林带策略 (BOLL)',
            'principle': '布林带由中轨（移动平均线）、上轨和下轨（中轨±2 倍标准差）组成。当价格跌破下轨时可能反弹，考虑买入；当价格突破上轨时可能回调，考虑卖出。',
            'params': [
                {'name': 'period', 'label': '周期', 'default': 20, 'description': '移动平均线和标准差计算的时间周期'},
                {'name': 'stdDev', 'label': '标准差倍数', 'default': 2, 'description': '上下轨距离中轨的标准差倍数'}
            ],
            'scenarios': '适用于波动性较大的市场，能够捕捉价格在区间内的波动。',
            'risks': '在强烈趋势市场中，价格可能持续在上轨或下轨外运行，导致过早反向交易。'
        },
        'MACD': {
            'name': '指数平滑异同移动平均线 (MACD)',
            'principle': 'MACD 由 MACD 线（快线 EMA12-慢线 EMA26）、信号线（MACD 线的 EMA9）和柱状图组成。当 MACD 线上穿信号线时产生买入信号，当 MACD 线下穿信号线时产生卖出信号。',
            'params': [
                {'name': 'fastPeriod', 'label': '快线周期', 'default': 12, 'description': '快速 EMA 的时间周期'},
                {'name': 'slowPeriod', 'label': '慢线周期', 'default': 26, 'description': '慢速 EMA 的时间周期'},
                {'name': 'signalPeriod', 'label': '信号线周期', 'default': 9, 'description': '信号线的 EMA 周期'}
            ],
            'scenarios': '适用于趋势市场，能够有效识别趋势的开始和结束。',
            'risks': '信号可能滞后于价格，在快速变化的市场中可能错过最佳入场点。'
        },
        'KDJ': {
            'name': '随机指标 (KDJ)',
            'principle': 'KDJ 由 K 线、D 线和 J 线组成，反映价格在近期波动区间中的相对位置。当 K 线上穿 D 线且 K 线在低位（<20）时买入；当 K 线下穿 D 线且 K 线在高位（>80）时卖出。',
            'params': [
                {'name': 'kPeriod', 'label': 'K 线周期', 'default': 9, 'description': 'K 线计算的时间周期'},
                {'name': 'dPeriod', 'label': 'D 线周期', 'default': 3, 'description': 'D 线（K 线的 EMA）的时间周期'}
            ],
            'scenarios': '适用于短期交易，能够快速反应价格变化，适合捕捉短期反转。',
            'risks': '信号频繁，在震荡市中容易产生大量虚假信号。'
        }
    }
    
    return jsonify(strategies)


@app.route('/api/history', methods=['GET'])
def get_history():
    """获取历史记录"""
    history = load_history()
    return jsonify(history)


@app.route('/api/history/<int:history_id>', methods=['DELETE'])
def delete_history(history_id):
    """删除指定历史记录"""
    history = load_history()
    history = [h for h in history if h.get('id') != history_id]
    
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    
    return jsonify({'success': True, 'message': f'Deleted history {history_id}'})


@app.route('/api/history/clear', methods=['POST'])
def clear_history():
    """清空所有历史记录"""
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump([], f, ensure_ascii=False, indent=2)
    
    return jsonify({'success': True, 'message': 'History cleared'})


if __name__ == '__main__':
    print("="*60)
    print("智能标的回测系统 - 集成新架构版本")
    print("="*60)
    print("\n✓ 使用新架构的回测引擎")
    print("✓ 保留原有的 NLP 解析功能")
    print("✓ 完全兼容现有 API 接口")
    print("\n启动服务器...")
    print("访问地址：http://127.0.0.1:5002")
    print("="*60)
    
    app.run(debug=True, host='0.0.0.0', port=5002)
