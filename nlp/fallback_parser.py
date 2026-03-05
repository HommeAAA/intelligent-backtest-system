from __future__ import annotations

import re
from typing import Dict, Tuple


def parse_legacy_query(query: str) -> Tuple[Dict, list[str]]:
    text = (query or "").strip()
    lower = text.lower()

    params = {
        "symbol": "AAPL",
        "strategy": "MA",
        "startDate": "2023-01-01",
        "endDate": "2024-01-01",
        "initialCapital": 10000,
        "indicatorParams": {},
        "useRealData": False,
        "commissionRate": 0.001,
        "slippageRate": 0.001,
        "strategyDisplayName": None,
    }

    warnings = []

    symbol_map = {
        "apple": "AAPL",
        "aapl": "AAPL",
        "microsoft": "MSFT",
        "msft": "MSFT",
        "google": "GOOGL",
        "googl": "GOOGL",
        "tesla": "TSLA",
        "tsla": "TSLA",
        "amazon": "AMZN",
        "amzn": "AMZN",
        "nvidia": "NVDA",
        "nvda": "NVDA",
        "meta": "META",
        "gold": "GC=F",
        "silver": "SI=F",
        "oil": "CL=F",
        "btc": "BTC-USD",
        "bitcoin": "BTC-USD",
        "eth": "ETH-USD",
        "ethereum": "ETH-USD",
        "sp500": "^GSPC",
        "nasdaq": "^IXIC",
        "dow": "^DJI",
        "hs300": "000300.SS",
        "maotai": "600519.SS",
        "\u82f9\u679c": "AAPL",
        "\u5fae\u8f6f": "MSFT",
        "\u8c37\u6b4c": "GOOGL",
        "\u7279\u65af\u62c9": "TSLA",
        "\u4e9a\u9a6c\u900a": "AMZN",
        "\u82f1\u4f1f\u8fbe": "NVDA",
        "\u9ec4\u91d1": "GC=F",
        "\u767d\u94f6": "SI=F",
        "\u539f\u6cb9": "CL=F",
        "\u6bd4\u7279\u5e01": "BTC-USD",
        "\u4ee5\u592a\u574a": "ETH-USD",
        "\u8305\u53f0": "600519.SS",
        "\u6caa\u6df1300": "000300.SS",
    }

    for key, value in symbol_map.items():
        if key in lower:
            params["symbol"] = value
            break

    if "real" in lower or "\u771f\u5b9e" in lower or "yfinance" in lower:
        params["useRealData"] = True

    if any(token in lower for token in ("rsi", "\u76f8\u5bf9\u5f3a\u5f31")):
        params["strategy"] = "RSI"
        params["indicatorParams"] = {"period": 14, "oversold": 30, "overbought": 70}
    elif any(token in lower for token in ("boll", "bollinger", "\u5e03\u6797")):
        params["strategy"] = "BOLL"
        params["indicatorParams"] = {"period": 20, "stdDev": 2}
    elif "macd" in lower:
        params["strategy"] = "MACD"
        params["indicatorParams"] = {"fastPeriod": 12, "slowPeriod": 26, "signalPeriod": 9}
    elif "kdj" in lower:
        params["strategy"] = "KDJ"
        params["indicatorParams"] = {"kPeriod": 9, "dPeriod": 3}
    else:
        params["strategy"] = "MA"
        params["indicatorParams"] = {"fastPeriod": 5, "slowPeriod": 20}

    date_pattern = re.compile(r"(\d{4})[-/\u5e74](\d{1,2})[-/\u6708](\d{1,2})")
    compact_pattern = re.compile(r"(\d{4})(\d{2})(\d{2})")
    dates = []

    for match in date_pattern.finditer(lower):
        year, month, day = match.groups()
        dates.append(f"{year}-{month.zfill(2)}-{day.zfill(2)}")
    for match in compact_pattern.finditer(lower):
        year, month, day = match.groups()
        dates.append(f"{year}-{month.zfill(2)}-{day.zfill(2)}")

    if len(dates) >= 2:
        params["startDate"] = dates[0]
        params["endDate"] = dates[1]
    elif len(dates) == 1:
        warnings.append("Only one date found; using default endDate")
        params["startDate"] = dates[0]

    capital_match = re.search(
        r"(?:capital|initial\s*capital|fund|funding|\u8d44\u91d1|\u672c\u91d1|\u521d\u59cb\u8d44\u91d1)\D*(\d+(?:\.\d+)?)\s*(\u4e07|k|m|million|\u5343)?",
        lower,
    )
    if not capital_match:
        capital_match = re.search(r"(\d+(?:\.\d+)?)\s*(\u4e07|k|m|million|\u5343)\b", lower)

    if capital_match:
        number = float(capital_match.group(1))
        unit = capital_match.group(2)
        if unit in {"\u4e07"}:
            number *= 10000
        elif unit in {"k", "\u5343"}:
            number *= 1000
        elif unit in {"m", "million"}:
            number *= 1000000
        if number >= 100:
            params["initialCapital"] = int(number)

    if not text:
        warnings.append("Empty query received, defaults applied")

    return params, warnings


def infer_market(symbol: str) -> str:
    if symbol.endswith(".SS") or symbol.endswith(".SZ"):
        return "CN"
    if symbol.endswith(".HK"):
        return "HK"
    if symbol.endswith("-USD"):
        return "CRYPTO"
    if symbol.startswith("^"):
        return "INDEX"
    if "=" in symbol:
        return "FUTURES"
    return "US"



