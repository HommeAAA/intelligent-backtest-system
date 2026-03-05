from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from integration import BacktestAdapter
from pydantic import ValidationError

from .compiler import (
    build_strategy_summary,
    compile_dsl,
    dsl_to_legacy_params,
    empty_result_template,
)
from .dsl_models import ParseResult, StrategyDSL
from .errors import BacktestExecutionError, CompileError, DSLValidationError
from .llm_parser import NaturalLanguageDSLParser
from .validation import validate_dsl_semantics


class ConfirmationStore:
    def __init__(self, ttl_seconds: int = 900):
        self.ttl = timedelta(seconds=ttl_seconds)
        self._items: Dict[str, Dict] = {}

    def create(self, payload: Dict) -> str:
        token = uuid.uuid4().hex
        self._items[token] = {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        self._cleanup()
        return token

    def consume(self, token: str) -> Dict:
        self._cleanup()
        record = self._items.pop(token, None)
        if record is None:
            raise BacktestExecutionError("Invalid or expired confirmation token")
        return record["payload"]

    def _cleanup(self):
        now = datetime.now(timezone.utc)
        expired = []
        for token, value in self._items.items():
            created = datetime.fromisoformat(value["created_at"])
            if now - created > self.ttl:
                expired.append(token)
        for token in expired:
            self._items.pop(token, None)


class BacktestNLService:
    def __init__(self, audit_file: str = "backtest_audit_log.jsonl"):
        self.parser = NaturalLanguageDSLParser()
        self.adapter = BacktestAdapter()
        self.confirmations = ConfirmationStore()
        self.audit_file = audit_file

    def parse_preview(self, query: str) -> Dict:
        parse_output = self.parser.parse(query)
        dsl = parse_output.dsl
        warnings, _ = validate_dsl_semantics(dsl)
        merged_warnings = list(dict.fromkeys(parse_output.warnings + warnings))

        token_payload = {
            "query": query,
            "dsl": dsl.model_dump(),
            "warnings": merged_warnings,
            "trace": parse_output.trace.model_dump(),
        }
        token = self.confirmations.create(token_payload)

        summary = build_strategy_summary(dsl, merged_warnings)
        parse_result = ParseResult(
            dsl=dsl,
            summary=summary,
            warnings=merged_warnings,
            confirmation_token=token,
            trace=parse_output.trace,
        )

        self._append_audit(
            {
                "event": "parse_preview",
                "query": query,
                "dsl": parse_result.dsl.model_dump(),
                "confirmed": False,
                "error_code": None,
                "warnings": merged_warnings,
            }
        )

        return {
            "success": True,
            "mode": "preview",
            "requiresConfirmation": True,
            "strategy_summary": parse_result.summary,
            "dsl": parse_result.dsl.model_dump(),
            "warnings": parse_result.warnings,
            "confirmation_token": parse_result.confirmation_token,
            "parse_trace": parse_result.trace.model_dump(),
            "parsed": dsl_to_legacy_params(dsl),
            "result": empty_result_template(dsl),
        }

    def confirm_and_execute(self, confirmation_token: str) -> Dict:
        payload = self.confirmations.consume(confirmation_token)
        query = payload["query"]

        dsl = StrategyDSL.model_validate(payload["dsl"])
        compiled = compile_dsl(dsl)

        try:
            backtest_result = self.adapter.run_compiled_backtest(compiled, query=query)
        except Exception as exc:
            self._append_audit(
                {
                    "event": "confirm_execute",
                    "query": query,
                    "dsl": dsl.model_dump(),
                    "confirmed": True,
                    "error_code": "BACKTEST_ERROR",
                    "error": str(exc),
                }
            )
            raise BacktestExecutionError(str(exc)) from exc

        self._append_audit(
            {
                "event": "confirm_execute",
                "query": query,
                "dsl": dsl.model_dump(),
                "confirmed": True,
                "error_code": None,
                "result": {
                    "symbol": backtest_result.get("symbol"),
                    "strategy": backtest_result.get("strategy"),
                    "totalReturn": backtest_result.get("totalReturn"),
                },
            }
        )

        return {
            "success": True,
            "mode": "executed",
            "query": query,
            "parsed": compiled.legacy_params,
            "result": backtest_result,
            "parse_trace": payload.get("trace", {}),
            "dsl": dsl.model_dump(),
        }

    def execute_with_params(self, params: Dict, query: str = "") -> Dict:
        if "dsl" in params:
            try:
                dsl = StrategyDSL.model_validate(params["dsl"])
            except ValidationError as exc:
                raise DSLValidationError("Invalid StrategyDSL payload", details={"errors": exc.errors()}) from exc

            warnings, _ = validate_dsl_semantics(dsl)
            compiled = compile_dsl(dsl)
            result = self.adapter.run_compiled_backtest(compiled, query=query)
            parsed = compiled.legacy_params
            trace = {
                "provider": "direct_dsl",
                "model": "none",
                "attempts": 0,
                "fallback_used": False,
                "warnings": warnings,
                "raw_outputs": [],
            }
        else:
            result = self.adapter.run_backtest(params, query=query)
            parsed = params
            trace = {
                "provider": "legacy_params",
                "model": "none",
                "attempts": 0,
                "fallback_used": False,
                "warnings": [],
                "raw_outputs": [],
            }

        self._append_audit(
            {
                "event": "direct_execute",
                "query": query,
                "dsl": params.get("dsl") if isinstance(params, dict) else None,
                "confirmed": True,
                "error_code": None,
                "result": {
                    "symbol": result.get("symbol"),
                    "strategy": result.get("strategy"),
                    "totalReturn": result.get("totalReturn"),
                },
            }
        )

        return {
            "success": True,
            "mode": "executed",
            "parsed": parsed,
            "result": result,
            "parse_trace": trace,
        }
    def _append_audit(self, record: Dict):
        line = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **record,
        }
        with open(self.audit_file, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")






