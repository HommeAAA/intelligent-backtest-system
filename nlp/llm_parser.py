from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from pydantic import ValidationError

from .compiler import legacy_params_to_dsl
from .dsl_models import ParseTrace, StrategyDSL
from .errors import ParseError
from .fallback_parser import parse_legacy_query
from .validation import validate_dsl_semantics


class BaseProvider:
    name = "base"

    def is_available(self) -> bool:
        return False

    def generate(self, prompt: str) -> str:
        raise NotImplementedError


class OpenAIProvider(BaseProvider):
    name = "openai"

    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")

    def is_available(self) -> bool:
        return bool(self.api_key)

    def generate(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": "You are a strict parser. Return valid JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
        }

        req = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=45) as response:
            body = json.loads(response.read().decode("utf-8"))

        return body["choices"][0]["message"]["content"]


class LocalModelProvider(BaseProvider):
    name = "local"

    def __init__(self):
        self.url = os.getenv("LOCAL_LLM_URL", "").strip()
        self.model = os.getenv("LOCAL_LLM_MODEL", "local-model")

    def is_available(self) -> bool:
        return bool(self.url)

    def generate(self, prompt: str) -> str:
        payload = {"prompt": prompt, "model": self.model}
        req = urllib.request.Request(
            url=self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=45) as response:
            body = json.loads(response.read().decode("utf-8"))

        if isinstance(body, dict):
            for key in ("output", "content", "text", "result"):
                if key in body:
                    return body[key]
        if isinstance(body, str):
            return body
        return json.dumps(body)


@dataclass
class ParseOutput:
    dsl: StrategyDSL
    warnings: List[str]
    trace: ParseTrace


class NaturalLanguageDSLParser:
    def __init__(self, max_retries: int = 2):
        self.max_retries = max_retries
        self.providers = [OpenAIProvider(), LocalModelProvider()]

    def parse(self, query: str) -> ParseOutput:
        query = (query or "").strip()
        if not query:
            raise ParseError("Query is required")

        schema_json = json.dumps(StrategyDSL.model_json_schema(), ensure_ascii=True)
        errors: List[str] = []

        for provider in self.providers:
            if not provider.is_available():
                continue

            raw_outputs: List[str] = []
            for attempt in range(self.max_retries + 1):
                prompt = self._build_prompt(query, schema_json, errors[-1] if errors else None)
                try:
                    raw = provider.generate(prompt)
                    raw_outputs.append(raw)

                    parsed_json = self._extract_json(raw)
                    dsl = StrategyDSL.model_validate(parsed_json)
                    warnings, _ = validate_dsl_semantics(dsl)

                    trace = ParseTrace(
                        provider=provider.name,
                        model=getattr(provider, "model", provider.name),
                        attempts=attempt,
                        fallback_used=False,
                        warnings=warnings,
                        raw_outputs=raw_outputs,
                    )
                    return ParseOutput(dsl=dsl, warnings=warnings, trace=trace)
                except (json.JSONDecodeError, ValidationError, ValueError, urllib.error.URLError) as exc:
                    errors.append(f"{provider.name} attempt {attempt}: {exc}")
                    continue

        fallback_params, fallback_warnings = parse_legacy_query(query)
        dsl = legacy_params_to_dsl(fallback_params, query=query, warnings=fallback_warnings)
        semantic_warnings, _ = validate_dsl_semantics(dsl)
        merged_warnings = list(dict.fromkeys(fallback_warnings + semantic_warnings + ["LLM unavailable or invalid output; fallback parser used"]))

        trace = ParseTrace(
            provider="fallback",
            model="rule-based",
            attempts=0,
            fallback_used=True,
            warnings=merged_warnings,
            raw_outputs=errors,
        )

        return ParseOutput(dsl=dsl, warnings=merged_warnings, trace=trace)

    def _build_prompt(self, query: str, schema_json: str, previous_error: Optional[str]) -> str:
        repair_hint = ""
        if previous_error:
            repair_hint = (
                "Previous output failed validation. "
                f"Error: {previous_error}. "
                "Return corrected JSON only."
            )

        return (
            "Convert this trading backtest request into JSON that matches the provided JSON Schema. "
            "Constraints: single-asset, LONG_ONLY, timeframe 1d preferred, no executable code. "
            "If dates/capital/params are missing, use sensible defaults and include rationale in metadata.defaults. "
            "Return JSON only.\n\n"
            f"Query:\n{query}\n\n"
            f"Schema:\n{schema_json}\n\n"
            f"{repair_hint}"
        )

    @staticmethod
    def _extract_json(raw: str) -> Dict:
        text = raw.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.startswith("json"):
                text = text[4:].strip()

        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end < start:
            raise json.JSONDecodeError("No JSON object found", text, 0)

        return json.loads(text[start : end + 1])

