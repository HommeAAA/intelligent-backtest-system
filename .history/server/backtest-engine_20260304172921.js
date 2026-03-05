const generateMockData = (symbol, startDate, endDate) => {
  const start = new Date(startDate);
  const end = new Date(endDate);
  const data = [];
  let currentPrice = 100 + Math.random() * 100;
  
  const current = new Date(start);
  while (current <= end) {
    const change = (Math.random() - 0.48) * 5;
    currentPrice = Math.max(10, currentPrice + change);
    
    const open = currentPrice + (Math.random() - 0.5) * 3;
    const high = Math.max(open, currentPrice) + Math.random() * 2;
    const low = Math.min(open, currentPrice) - Math.random() * 2;
    const close = currentPrice;
    const volume = Math.floor(1000000 + Math.random() * 5000000);
    
    data.push({
      date: current.toISOString().split('T')[0],
      open: parseFloat(open.toFixed(2)),
      high: parseFloat(high.toFixed(2)),
      low: parseFloat(low.toFixed(2)),
      close: parseFloat(close.toFixed(2)),
      volume
    });
    
    current.setDate(current.getDate() + 1);
  }
  
  return data;
};

const calculateMA = (data, period) => {
  const result = [];
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      result.push(null);
    } else {
      let sum = 0;
      for (let j = 0; j < period; j++) {
        sum += data[i - j].close;
      }
      result.push(sum / period);
    }
  }
  return result;
};

const calculateRSI = (data, period = 14) => {
  const result = [];
  const gains = [];
  const losses = [];
  
  for (let i = 1; i < data.length; i++) {
    const change = data[i].close - data[i - 1].close;
    gains.push(change > 0 ? change : 0);
    losses.push(change < 0 ? -change : 0);
  }
  
  for (let i = 0; i < data.length; i++) {
    if (i < period) {
      result.push(null);
    } else {
      let avgGain = 0;
      let avgLoss = 0;
      for (let j = 0; j < period; j++) {
        avgGain += gains[i - j - 1];
        avgLoss += losses[i - j - 1];
      }
      avgGain /= period;
      avgLoss /= period;
      
      const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
      const rsi = 100 - (100 / (1 + rs));
      result.push(rsi);
    }
  }
  
  return result;
};

const calculateBOLL = (data, period = 20, stdDev = 2) => {
  const middle = [];
  const upper = [];
  const lower = [];
  
  for (let i = 0; i < data.length; i++) {
    if (i < period - 1) {
      middle.push(null);
      upper.push(null);
      lower.push(null);
    } else {
      let sum = 0;
      for (let j = 0; j < period; j++) {
        sum += data[i - j].close;
      }
      const ma = sum / period;
      
      let variance = 0;
      for (let j = 0; j < period; j++) {
        variance += Math.pow(data[i - j].close - ma, 2);
      }
      const std = Math.sqrt(variance / period);
      
      middle.push(ma);
      upper.push(ma + stdDev * std);
      lower.push(ma - stdDev * std);
    }
  }
  
  return { middle, upper, lower };
};

const runBacktest = async (params) => {
  const { symbol, strategy, startDate, endDate, initialCapital, indicatorParams } = params;
  
  const priceData = generateMockData(symbol, startDate, endDate);
  const trades = [];
  let capital = initialCapital;
  let position = 0;
  let entryPrice = 0;
  const equityCurve = [];
  
  let signals = [];
  
  if (strategy === 'MA') {
    const fastMA = calculateMA(priceData, indicatorParams.fastPeriod || 5);
    const slowMA = calculateMA(priceData, indicatorParams.slowPeriod || 20);
    
    for (let i = 0; i < priceData.length; i++) {
      if (i < indicatorParams.slowPeriod) {
        signals.push(null);
        continue;
      }
      
      const prevFastMA = fastMA[i - 1];
      const prevSlowMA = slowMA[i - 1];
      const currFastMA = fastMA[i];
      const currSlowMA = slowMA[i];
      
      if (prevFastMA <= prevSlowMA && currFastMA > currSlowMA) {
        signals.push('BUY');
      } else if (prevFastMA >= prevSlowMA && currFastMA < currSlowMA) {
        signals.push('SELL');
      } else {
        signals.push(null);
      }
    }
  } else if (strategy === 'RSI') {
    const rsi = calculateRSI(priceData, indicatorParams.period || 14);
    const oversold = indicatorParams.oversold || 30;
    const overbought = indicatorParams.overbought || 70;
    
    for (let i = 0; i < priceData.length; i++) {
      if (rsi[i] === null) {
        signals.push(null);
        continue;
      }
      
      if (rsi[i - 1] >= oversold && rsi[i] < oversold) {
        signals.push('BUY');
      } else if (rsi[i - 1] <= overbought && rsi[i] > overbought) {
        signals.push('SELL');
      } else {
        signals.push(null);
      }
    }
  } else if (strategy === 'BOLL') {
    const boll = calculateBOLL(priceData, indicatorParams.period || 20, indicatorParams.stdDev || 2);
    
    for (let i = 0; i < priceData.length; i++) {
      if (boll.lower[i] === null) {
        signals.push(null);
        continue;
      }
      
      const price = priceData[i].close;
      
      if (price < boll.lower[i] && priceData[i - 1].close >= boll.lower[i - 1]) {
        signals.push('BUY');
      } else if (price > boll.upper[i] && priceData[i - 1].close <= boll.upper[i - 1]) {
        signals.push('SELL');
      } else {
        signals.push(null);
      }
    }
  }
  
  for (let i = 0; i < priceData.length; i++) {
    const signal = signals[i];
    const price = priceData[i].close;
    const date = priceData[i].date;
    
    if (signal === 'BUY' && position === 0) {
      const shares = Math.floor(capital / price);
      if (shares > 0) {
        position = shares;
        entryPrice = price;
        capital -= shares * price;
        trades.push({
          date,
          type: 'BUY',
          price,
          shares,
          value: shares * price
        });
      }
    } else if (signal === 'SELL' && position > 0) {
      const proceeds = position * price;
      const profit = proceeds - (position * entryPrice);
      capital += proceeds;
      trades.push({
        date,
        type: 'SELL',
        price,
        shares: position,
        value: proceeds,
        profit: parseFloat(profit.toFixed(2))
      });
      position = 0;
      entryPrice = 0;
    }
    
    const totalEquity = capital + (position * price);
    equityCurve.push({
      date,
      equity: parseFloat(totalEquity.toFixed(2))
    });
  }
  
  if (position > 0) {
    const lastPrice = priceData[priceData.length - 1].close;
    const proceeds = position * lastPrice;
    const profit = proceeds - (position * entryPrice);
    capital += proceeds;
    trades.push({
      date: priceData[priceData.length - 1].date,
      type: 'SELL (Final)',
      price: lastPrice,
      shares: position,
      value: proceeds,
      profit: parseFloat(profit.toFixed(2))
    });
  }
  
  const finalEquity = capital;
  const totalReturn = ((finalEquity - initialCapital) / initialCapital) * 100;
  const winningTrades = trades.filter(t => t.type === 'SELL' || t.type === 'SELL (Final)').filter(t => t.profit > 0).length;
  const totalSellTrades = trades.filter(t => t.type === 'SELL' || t.type === 'SELL (Final)').length;
  const winRate = totalSellTrades > 0 ? (winningTrades / totalSellTrades) * 100 : 0;
  const totalProfit = trades.filter(t => t.type === 'SELL' || t.type === 'SELL (Final)').reduce((sum, t) => sum + t.profit, 0);
  
  return {
    symbol,
    strategy,
    params: indicatorParams,
    startDate,
    endDate,
    initialCapital,
    finalEquity: parseFloat(finalEquity.toFixed(2)),
    totalReturn: parseFloat(totalReturn.toFixed(2)),
    totalProfit: parseFloat(totalProfit.toFixed(2)),
    winRate: parseFloat(winRate.toFixed(2)),
    totalTrades: trades.length,
    trades,
    equityCurve,
    priceData
  };
};

module.exports = { runBacktest };
