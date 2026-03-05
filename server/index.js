const express = require('express');
const cors = require('cors');
require('dotenv').config();

const nlpParser = require('./nlp-parser');
const backtestEngine = require('./backtest-engine');

const app = express();
const PORT = process.env.PORT || 5000;

app.use(cors());
app.use(express.json());

app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', message: 'Backtest server is running' });
});

app.post('/api/backtest', async (req, res) => {
  try {
    const { query } = req.body;
    
    if (!query) {
      return res.status(400).json({ error: 'Query is required' });
    }

    const parsedParams = nlpParser.parseQuery(query);
    const backtestResult = await backtestEngine.runBacktest(parsedParams);

    res.json({
      success: true,
      parsed: parsedParams,
      result: backtestResult
    });
  } catch (error) {
    console.error('Backtest error:', error);
    res.status(500).json({
      success: false,
      error: error.message || 'Failed to run backtest'
    });
  }
});

app.listen(PORT, () => {
  console.log(`Server is running on port ${PORT}`);
});
