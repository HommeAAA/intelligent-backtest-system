# 🎯 智能标的回测系统

一个功能强大的金融交易策略回测系统，支持自然语言输入、自定义策略配置、多种技术指标和全面的回测报告。

## ✨ 核心特性

### 🌟 自然语言解析
- 支持中文自然语言输入
- 智能识别交易标的（美股、A股、期货、加密货币等）
- 自动解析策略类型、时间范围和资金配置
- 支持中文标点符号和多种表达方式

### 📊 内置策略
- **均线策略 (MA)**: 双均线交叉交易
- **RSI策略**: 相对强弱指标超买超卖
- **布林带策略 (BOLL)**: 价格突破布林带
- **MACD策略**: 指数平滑异同移动平均线
- **KDJ策略**: 随机指标交易
- **亚盘欧盘策略**: 时区交易策略
- **自定义策略**: 完全自定义交易条件

### 🔧 自定义策略系统
支持灵活的策略配置：
- **时区条件**: 亚盘、欧盘、美盘开盘时间
- **价格条件**: 价格高于/低于特定值
- **索引条件**: 偶数天/奇数天交易
- **逻辑组合**: AND/OR条件组合

### 📈 回测指标
- 总收益率、最终权益、总盈利
- 胜率、盈亏比、平均盈利/亏损
- 最大回撤、夏普比率、索提诺比率
- 交易次数、手续费、滑点模拟

### 💻 用户界面
- 现代化玻璃拟态设计
- 实时数据可视化（Chart.js）
- 策略参数配置界面
- 历史记录查看和管理
- 参数预设保存/加载功能

## 🚀 快速开始

### 环境要求
- Python 3.7+
- Flask
- Flask-CORS
- yfinance（可选，用于获取真实数据）

### 安装依赖

```bash
pip install flask flask-cors yfinance
```

### 启动服务

```bash
python app.py
```

访问 http://127.0.0.1:5002 即可使用系统。

## 📖 使用指南

### 自然语言输入示例

```
回测苹果股票，均线策略，从2023-01-01到2024-01-01，初始资金10万
黄金，亚盘买入美盘卖出，从2025-01-01到2026-04-01，初始资金100万
特斯拉RSI策略，真实数据
微软布林带策略
```

### 自定义策略配置

```python
custom_config = {
    'strategyName': '我的自定义策略',
    'buyConditions': [
        {'type': 'timezone', 'value': 'asia', 'operator': 'equals'}
    ],
    'buyLogic': 'AND',
    'sellConditions': [
        {'type': 'timezone', 'value': 'europe', 'operator': 'equals'}
    ],
    'sellLogic': 'AND'
}

params = {
    'symbol': 'GC=F',
    'strategy': 'CUSTOM',
    'startDate': '2025-01-01',
    'endDate': '2026-04-01',
    'initialCapital': 1000000,
    'indicatorParams': {
        'customConfig': custom_config
    },
    'commissionRate': 0.001,
    'slippageRate': 0.001
}
```

### API接口

#### 回测接口
```bash
POST /api/backtest
Content-Type: application/json

{
  "query": "黄金，亚盘买入美盘卖出，从2025-01-01到2026-04-01，初始资金100万"
}
```

#### 参数回测接口
```bash
POST /api/backtest-with-params
Content-Type: application/json

{
  "params": {
    "symbol": "GC=F",
    "strategy": "MA",
    "startDate": "2023-01-01",
    "endDate": "2024-01-01",
    "initialCapital": 100000,
    "indicatorParams": {
      "fastPeriod": 5,
      "slowPeriod": 20
    }
  }
}
```

#### 策略信息接口
```bash
GET /api/strategy-info
```

#### 历史记录接口
```bash
GET /api/history
```

## 🎨 支持的交易标的

### 美股
- 苹果 (AAPL)、微软 (MSFT)、谷歌 (GOOGL)
- 特斯拉 (TSLA)、亚马逊 (AMZN)、英伟达 (NVDA)
- Meta (META)、阿里巴巴 (BABA)、京东 (JD)
- 百度 (BIDU)、拼多多 (PDD)、网易 (NTES)

### A股
- 贵州茅台 (600519.SS)、招商银行 (600036.SS)
- 宁德时代 (300750.SZ)、比亚迪 (002594.SZ)
- 沪深300 (000300.SS)

### 期货和加密货币
- 黄金 (GC=F)、白银 (SI=F)、原油 (CL=F)
- 比特币 (BTC-USD)、以太坊 (ETH-USD)

### 指数
- 标普500 (^GSPC)、纳斯达克 (^IXIC)、道琼斯 (^DJI)

## 📊 回测报告示例

```
=== 回测结果 ===
标的: GC=F
策略: 亚盘美盘策略
时间范围: 2025-01-01 ~ 2026-04-01
初始资金: ¥1,000,000

最终权益: ¥656,125.46
总收益率: -34.39%
总盈利: ¥-208,352.53
胜率: 51.23%
盈亏比: 0.64
平均盈利: ¥5,127.07
平均亏损: ¥8,024.04
最大回撤: 35.73%
夏普比率: -2.98
索提诺比率: -4.52
交易次数: 324
手续费率: 0.1%
滑点率: 0.1%
```

## 🏗️ 项目结构

```
backtrace/
├── app.py                 # Flask主应用
├── requirements.txt       # 项目依赖
├── backtest_history.json  # 回测历史记录
├── static/
│   └── index.html        # 前端界面
├── test_*.py             # 测试脚本
└── README.md             # 项目文档
```

## 🔧 技术栈

- **后端**: Flask, Flask-CORS
- **前端**: HTML5, Tailwind CSS, Chart.js
- **数据处理**: yfinance (可选)
- **数据存储**: JSON文件存储

## 📝 开发历程

### 第一阶段：基础功能
- ✅ 实现自然语言解析
- ✅ 支持5种内置策略
- ✅ 回测引擎核心功能
- ✅ 基础UI界面

### 第二阶段：UI优化
- ✅ 玻璃拟态设计风格
- ✅ Tailwind CSS美化
- ✅ Chart.js数据可视化
- ✅ 响应式布局

### 第三阶段：功能增强
- ✅ 支持多种金融品种
- ✅ 策略介绍弹窗
- ✅ 全屏加载提示
- ✅ 参数修改功能
- ✅ 历史记录管理

### 第四阶段：高级功能
- ✅ 交易成本和滑点模拟
- ✅ 盈亏比等新指标
- ✅ 亚盘欧盘策略
- ✅ 中文标点符号处理
- ✅ 动态策略名称显示

### 第五阶段：通用策略系统
- ✅ 自定义策略配置
- ✅ 条件评估引擎
- ✅ 多种条件类型支持
- ✅ AND/OR逻辑组合

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 👨‍💻 作者

智能标的回测系统开发团队

## 🙏 致谢

感谢所有开源项目的贡献者，特别是：
- Flask
- Tailwind CSS
- Chart.js
- yfinance

---

**注意**: 本系统仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。
