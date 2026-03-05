const parseQuery = (query) => {
  const lowerQuery = query.toLowerCase();
  const params = {
    symbol: 'AAPL',
    strategy: 'MA',
    startDate: '2023-01-01',
    endDate: '2024-01-01',
    initialCapital: 10000,
    indicatorParams: {}
  };

  const stockSymbols = {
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
  };

  for (const [keyword, symbol] of Object.entries(stockSymbols)) {
    if (lowerQuery.includes(keyword)) {
      params.symbol = symbol;
      break;
    }
  }

  if (lowerQuery.includes('均线') || lowerQuery.includes('ma') || lowerQuery.includes('移动平均')) {
    params.strategy = 'MA';
    
    const fastMatch = lowerQuery.match(/短[期线]?(\d+)/) || lowerQuery.match(/快[期线]?(\d+)/) || lowerQuery.match(/ma(\d+)/);
    const slowMatch = lowerQuery.match(/长[期线]?(\d+)/) || lowerQuery.match(/慢[期线]?(\d+)/);
    
    params.indicatorParams.fastPeriod = fastMatch ? parseInt(fastMatch[1]) : 5;
    params.indicatorParams.slowPeriod = slowMatch ? parseInt(slowMatch[1]) : 20;
  }

  if (lowerQuery.includes('rsi') || lowerQuery.includes('相对强弱')) {
    params.strategy = 'RSI';
    const rsiMatch = lowerQuery.match(/rsi[_\s]?(\d+)/) || lowerQuery.match(/rsi(\d+)/);
    params.indicatorParams.period = rsiMatch ? parseInt(rsiMatch[1]) : 14;
    params.indicatorParams.overbought = 70;
    params.indicatorParams.oversold = 30;
  }

  if (lowerQuery.includes('布林') || lowerQuery.includes('bollinger') || lowerQuery.includes('boll')) {
    params.strategy = 'BOLL';
    params.indicatorParams.period = 20;
    params.indicatorParams.stdDev = 2;
  }

  const datePatterns = [
    /(\d{4})[-/年](\d{1,2})[-/月](\d{1,2})/,
    /(\d{4})(\d{2})(\d{2})/
  ];

  const dates = [];
  for (const pattern of datePatterns) {
    const matches = lowerQuery.matchAll(pattern);
    for (const match of matches) {
      if (match[1] && match[2] && match[3]) {
        dates.push(`${match[1]}-${match[2].padStart(2, '0')}-${match[3].padStart(2, '0')}`);
      }
    }
  }

  if (dates.length >= 2) {
    params.startDate = dates[0];
    params.endDate = dates[1];
  }

  const capitalMatch = lowerQuery.match(/(\d+)[万千]?/);
  if (capitalMatch) {
    let amount = parseInt(capitalMatch[1]);
    if (lowerQuery.includes('万')) {
      amount *= 10000;
    }
    params.initialCapital = amount;
  }

  return params;
};

module.exports = { parseQuery };
