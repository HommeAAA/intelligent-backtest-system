from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Dict, Tuple

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from nlp import BacktestExecutionError, BacktestNLService, BacktestPipelineError
from nlp.fallback_parser import parse_legacy_query


app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

HISTORY_FILE = "backtest_history.json"
SERVICE = BacktestNLService()


def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except json.JSONDecodeError:
            # Recover from corrupted history file to avoid breaking API flows.
            backup_name = f"{HISTORY_FILE}.corrupt.{datetime.now().strftime('%Y%m%d%H%M%S')}"
            try:
                os.replace(HISTORY_FILE, backup_name)
            except OSError:
                pass
            return []
    return []


def save_history(record: Dict):
    history = load_history()
    record["id"] = len(history) + 1
    record["created_at"] = datetime.now().isoformat()
    history.insert(0, record)
    history = history[:50]
    with open(HISTORY_FILE, "w", encoding="utf-8") as handle:
        json.dump(history, handle, ensure_ascii=False, indent=2)
    return record


def parse_query(query: str) -> Dict:
    params, _ = parse_legacy_query(query)
    return params


def run_backtest(params: Dict, query: str = "") -> Dict:
    return SERVICE.adapter.run_backtest(params, query=query)


def _error_payload(exc: Exception) -> Tuple[Dict, int]:
    if isinstance(exc, BacktestPipelineError):
        status = 400
        if isinstance(exc, BacktestExecutionError):
            status = 400 if "token" in str(exc).lower() else 500
        payload = {
            "success": False,
            "error": str(exc),
            "errorCode": exc.error_code,
            "details": getattr(exc, "details", {}),
        }
        return payload, status

    return {
        "success": False,
        "error": str(exc) or "Internal server error",
        "errorCode": "BACKTEST_ERROR",
    }, 500


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "message": "Backtest server is running",
            "architecture": "python-unified",
            "backtest_flow": "preview_then_confirm",
        }
    )


@app.route("/api/backtest", methods=["POST"])
def backtest_preview():
    try:
        data = request.json or {}
        query = (data.get("query") or "").strip()
        if not query:
            return jsonify({"success": False, "error": "Query is required", "errorCode": "PARSE_ERROR"}), 400

        response = SERVICE.parse_preview(query)
        return jsonify(response)
    except Exception as exc:
        payload, status = _error_payload(exc)
        return jsonify(payload), status


@app.route("/api/backtest/confirm", methods=["POST"])
def backtest_confirm():
    try:
        data = request.json or {}
        confirmation_token = data.get("confirmation_token") or data.get("confirmationToken")
        if not confirmation_token:
            return jsonify(
                {
                    "success": False,
                    "error": "confirmation_token is required",
                    "errorCode": "BACKTEST_ERROR",
                }
            ), 400

        response = SERVICE.confirm_and_execute(confirmation_token)

        save_history(
            {
                "query": response.get("query", ""),
                "parsed": response.get("parsed", {}),
                "dsl": response.get("dsl", {}),
                "result": response.get("result", {}),
                "confirmed": True,
                "parse_trace": response.get("parse_trace", {}),
            }
        )

        return jsonify(response)
    except Exception as exc:
        payload, status = _error_payload(exc)
        return jsonify(payload), status


@app.route("/api/backtest-with-params", methods=["POST"])
def backtest_with_params():
    try:
        data = request.json or {}
        params = data.get("params")
        if not isinstance(params, dict):
            return jsonify({"success": False, "error": "Params are required", "errorCode": "BACKTEST_ERROR"}), 400

        response = SERVICE.execute_with_params(params, query=data.get("query", ""))

        save_history(
            {
                "query": data.get("query", ""),
                "parsed": response.get("parsed", {}),
                "dsl": params.get("dsl", {}),
                "result": response.get("result", {}),
                "confirmed": True,
                "parse_trace": response.get("parse_trace", {}),
            }
        )

        return jsonify(response)
    except Exception as exc:
        payload, status = _error_payload(exc)
        return jsonify(payload), status


@app.route("/api/strategy-info", methods=["GET"])
def strategy_info():
    strategies = {
        "MA": {
            "name": "Moving Average Crossover",
            "params": [
                {"name": "fastPeriod", "default": 5},
                {"name": "slowPeriod", "default": 20},
            ],
        },
        "RSI": {
            "name": "RSI Mean Reversion",
            "params": [
                {"name": "period", "default": 14},
                {"name": "oversold", "default": 30},
                {"name": "overbought", "default": 70},
            ],
        },
        "BOLL": {
            "name": "Bollinger Bands",
            "params": [
                {"name": "period", "default": 20},
                {"name": "stdDev", "default": 2},
            ],
        },
        "MACD": {
            "name": "MACD Crossover",
            "params": [
                {"name": "fastPeriod", "default": 12},
                {"name": "slowPeriod", "default": 26},
                {"name": "signalPeriod", "default": 9},
            ],
        },
        "KDJ": {
            "name": "KDJ Oscillator",
            "params": [
                {"name": "kPeriod", "default": 9},
                {"name": "dPeriod", "default": 3},
            ],
        },
        "RULE": {
            "name": "Generic Rule Strategy (DSL)",
            "params": [
                {"name": "dsl", "default": {}},
            ],
        },
    }
    return jsonify({"success": True, "strategies": strategies})


@app.route("/api/history", methods=["GET"])
def get_history():
    try:
        return jsonify({"success": True, "history": load_history()})
    except Exception as exc:
        payload, status = _error_payload(exc)
        return jsonify(payload), status


@app.route("/api/history/<int:history_id>", methods=["DELETE"])
def delete_history(history_id: int):
    history = load_history()
    history = [item for item in history if item.get("id") != history_id]
    with open(HISTORY_FILE, "w", encoding="utf-8") as handle:
        json.dump(history, handle, ensure_ascii=False, indent=2)
    return jsonify({"success": True, "message": f"Deleted history {history_id}"})


@app.route("/api/history/clear", methods=["POST"])
def clear_history():
    with open(HISTORY_FILE, "w", encoding="utf-8") as handle:
        json.dump([], handle, ensure_ascii=False, indent=2)
    return jsonify({"success": True, "message": "History cleared"})


if __name__ == "__main__":
    app.run(port=5002, debug=True)



