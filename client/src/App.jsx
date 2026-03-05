import { useState } from 'react'
import axios from 'axios'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

function App() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const [parsed, setParsed] = useState(null)

  const examples = [
    '回测苹果股票，使用均线策略，从2023-01-01到2024-01-01，初始资金10万',
    '特斯拉RSI策略，2023年1月1日到2024年1月1日，5万本金',
    '微软股票布林带策略回测，资金20万'
  ]

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError('')
    setResult(null)
    setParsed(null)

    try {
      const response = await axios.post('/api/backtest', { query })
      setParsed(response.data.parsed)
      setResult(response.data.result)
    } catch (err) {
      setError(err.response?.data?.error || '请求失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const equityChartData = result ? {
    labels: result.equityCurve.map(d => d.date),
    datasets: [
      {
        label: '账户权益',
        data: result.equityCurve.map(d => d.equity),
        borderColor: '#667eea',
        backgroundColor: 'rgba(102, 126, 234, 0.1)',
        fill: true,
        tension: 0.4,
        pointRadius: 0
      }
    ]
  } : null

  const priceChartData = result ? {
    labels: result.priceData.map(d => d.date),
    datasets: [
      {
        label: '价格',
        data: result.priceData.map(d => d.close),
        borderColor: '#11998e',
        backgroundColor: 'rgba(17, 153, 142, 0.1)',
        fill: true,
        tension: 0.4,
        pointRadius: 0
      }
    ]
  } : null

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: true,
        position: 'top'
      }
    },
    scales: {
      x: {
        display: true,
        grid: {
          display: false
        }
      },
      y: {
        display: true,
        grid: {
          color: 'rgba(0, 0, 0, 0.05)'
        }
      }
    }
  }

  return (
    <div className="container">
      <div className="header">
        <h1>📊 智能标的回测系统</h1>
        <p>用自然语言描述你的回测策略，AI自动解析并执行</p>
      </div>

      <div className="card">
        <form onSubmit={handleSubmit}>
          <div className="input-section">
            <label>请输入回测要求</label>
            <textarea
              className="textarea"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="例如：回测苹果股票，使用均线策略，从2023-01-01到2024-01-01，初始资金10万"
              disabled={loading}
            />
          </div>

          <button
            type="submit"
            className="button"
            disabled={loading || !query.trim()}
          >
            {loading ? '正在回测...' : '开始回测'}
          </button>
        </form>

        <div className="examples">
          <h3>💡 试试这些例子</h3>
          <div className="example-list">
            {examples.map((example, index) => (
              <span
                key={index}
                className="example-tag"
                onClick={() => setQuery(example)}
              >
                {example}
              </span>
            ))}
          </div>
        </div>
      </div>

      {error && (
        <div className="card">
          <div className="error">❌ {error}</div>
        </div>
      )}

      {loading && (
        <div className="card">
          <div className="loading">
            <div className="spinner"></div>
            <p>正在解析自然语言并执行回测...</p>
          </div>
        </div>
      )}

      {parsed && (
        <div className="card">
          <div className="parsed-info">
            <h4>🔍 解析结果</h4>
            <ul>
              <li><strong>标的：</strong>{parsed.symbol}</li>
              <li><strong>策略：</strong>{parsed.strategy}</li>
              <li><strong>时间范围：</strong>{parsed.startDate} ~ {parsed.endDate}</li>
              <li><strong>初始资金：</strong>¥{parsed.initialCapital.toLocaleString()}</li>
              {parsed.indicatorParams && Object.keys(parsed.indicatorParams).length > 0 && (
                <li><strong>参数：</strong>{JSON.stringify(parsed.indicatorParams)}</li>
              )}
            </ul>
          </div>
        </div>
      )}

      {result && (
        <>
          <div className="card">
            <div className="stats-grid">
              <div className={`stat-card ${result.totalReturn >= 0 ? 'positive' : 'negative'}`}>
                <div className="stat-label">总收益率</div>
                <div className="stat-value">{result.totalReturn}%</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">最终权益</div>
                <div className="stat-value">¥{result.finalEquity.toLocaleString()}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">总盈利</div>
                <div className="stat-value">¥{result.totalProfit.toLocaleString()}</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">胜率</div>
                <div className="stat-value">{result.winRate}%</div>
              </div>
              <div className="stat-card">
                <div className="stat-label">交易次数</div>
                <div className="stat-value">{result.totalTrades}</div>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="section-title">📈 账户权益曲线</div>
            <div className="chart-container" style={{ height: '300px' }}>
              <Line data={equityChartData} options={chartOptions} />
            </div>
          </div>

          <div className="card">
            <div className="section-title">💰 价格走势</div>
            <div className="chart-container" style={{ height: '300px' }}>
              <Line data={priceChartData} options={chartOptions} />
            </div>
          </div>

          <div className="card">
            <div className="section-title">📋 交易记录</div>
            <table className="trades-table">
              <thead>
                <tr>
                  <th>日期</th>
                  <th>类型</th>
                  <th>价格</th>
                  <th>数量</th>
                  <th>金额</th>
                  <th>盈亏</th>
                </tr>
              </thead>
              <tbody>
                {result.trades.map((trade, index) => (
                  <tr key={index}>
                    <td>{trade.date}</td>
                    <td>{trade.type}</td>
                    <td>¥{trade.price.toFixed(2)}</td>
                    <td>{trade.shares}</td>
                    <td>¥{trade.value.toLocaleString()}</td>
                    <td>
                      {trade.profit !== undefined && (
                        <span className={trade.profit >= 0 ? 'profit-positive' : 'profit-negative'}>
                          {trade.profit >= 0 ? '+' : ''}¥{trade.profit.toFixed(2)}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}

export default App
