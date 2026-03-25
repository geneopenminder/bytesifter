from __future__ import annotations

import json
import re
from typing import Any

from .context_builder import build_llm_context, resolve_from_index
from .models import DebugPlan, SourceIndex
from .ollama_client import OllamaClient


class Planner:
    def __init__(self, ollama_client: OllamaClient, verbose: bool = False) -> None:
        self.ollama_client = ollama_client
        self.verbose = verbose

    def plan(self, user_request: str, source_index: SourceIndex) -> DebugPlan:
        requested_line = self._extract_requested_line(user_request)
        prompt, metadata = self._build_prompt(user_request, source_index)
        if self.verbose:
            print(
                "Planner context: "
                f"classes={metadata['class_count']} "
                f"snippets={metadata['snippet_count']} "
                f"summaryChars={metadata['summary_chars']} "
                f"snippetChars={metadata['snippet_chars']} "
                f"promptChars={metadata['prompt_chars']} "
                f"promptBytes={metadata['prompt_bytes']}"
            )
        try:
            llm_response = self.ollama_client.generate_json(prompt)
        except RuntimeError as exc:
            raise RuntimeError(
                f"{exc}; promptChars={metadata['prompt_chars']}; promptBytes={metadata['prompt_bytes']}; "
                f"classes={metadata['class_count']}; snippets={metadata['snippet_count']}"
            ) from exc
        try:
            return self._validate_llm_plan(llm_response, source_index, requested_line)
        except RuntimeError as exc:
            if self.verbose:
                print(f"Planner validation failed, retrying once: {exc}")
            repair_prompt = self._build_repair_prompt(user_request, llm_response, prompt)
            repaired_response = self.ollama_client.generate_json(repair_prompt)
            return self._validate_llm_plan(repaired_response, source_index, requested_line)

    def _build_prompt(self, user_request: str, source_index: SourceIndex) -> tuple[str, dict[str, int]]:
        llm_context = build_llm_context(source_index, max_snippet_chars=6000, max_classes=8)
        context_json = json.dumps(llm_context, ensure_ascii=False, indent=2)
        prompt = f"""You are planning a local JVM debugger action.
Return STRICT JSON only. No markdown. No prose outside JSON.

Use the provided source context to resolve the user's request.
Do not return guesses that are not grounded in the provided source index.
The user request must provide the JDWP connection endpoint as host and port.
Return host and port in the plan. Do not return a process id field.
If the user explicitly mentions a source code line number, the breakpoint must use that exact line number.
The user may also ask to show one or more argument or variable values after the breakpoint hits.
That post-breakpoint value-selection intent does NOT change the planning fields.
Always still return the full breakpoint plan fields for class, method, fqcn, file, methodStartLine, and breakpointLine.

User request:
{user_request}

Source context JSON:
{context_json}

Return JSON with exactly these fields:
{{
  "host": "127.0.0.1",
  "port": 5005,
  "className": "OrderService",
  "methodName": "processOrder",
  "resolvedFqcn": "com.example.demo.OrderService",
  "sourceFilePath": "/abs/path/OrderService.java",
  "sourceFileName": "OrderService.java",
  "methodStartLine": 87,
  "breakpointLine": 90,
  "reasoningSummary": "short explanation"
}}
"""
        metadata = {
            "class_count": len(source_index.classes),
            "snippet_count": len(llm_context["sourceChunks"]),
            "summary_chars": len(context_json),
            "snippet_chars": sum(len(item["snippet"]) for item in llm_context["sourceChunks"]),
            "prompt_chars": len(prompt),
            "prompt_bytes": len(prompt.encode("utf-8")),
        }
        return prompt, metadata

    def _build_repair_prompt(self, user_request: str, prior_response: dict[str, Any], original_prompt: str) -> str:
        prior_json = json.dumps(prior_response, ensure_ascii=False, indent=2)
        return f"""You previously returned incomplete JSON for a JVM debugger planning request.
Return STRICT JSON only. No markdown. No prose outside JSON.

Original user request:
{user_request}

Your previous incomplete JSON:
{prior_json}

You must return all required fields:
{{
  "host": "127.0.0.1",
  "port": 5005,
  "className": "OrderService",
  "methodName": "processOrder",
  "resolvedFqcn": "com.example.demo.OrderService",
  "sourceFilePath": "/abs/path/OrderService.java",
  "sourceFileName": "OrderService.java",
  "methodStartLine": 87,
  "breakpointLine": 87,
  "reasoningSummary": "short explanation"
}}

Use the same planning rules as before. The user may mention one or more specific variables or arguments to read after the breakpoint. Ignore that for plan shape and still return the complete breakpoint plan.

Original planning prompt:
{original_prompt}
"""

    def _validate_llm_plan(
        self,
        payload: dict[str, Any],
        source_index: SourceIndex,
        requested_line: int | None,
    ) -> DebugPlan:
        required = [
            "host",
            "port",
            "className",
            "methodName",
            "resolvedFqcn",
            "sourceFilePath",
            "sourceFileName",
            "methodStartLine",
            "breakpointLine",
            "reasoningSummary",
        ]
        missing = [field for field in required if field not in payload]
        if missing:
            raise RuntimeError(f"planner response missing fields: {missing}")

        host = str(payload["host"]).strip()
        if not host:
            raise RuntimeError("planner returned an invalid host")

        port = int(payload["port"])
        if port <= 0 or port > 65535:
            raise RuntimeError("planner returned an invalid port")

        method_start_line = int(payload["methodStartLine"])
        if method_start_line <= 0:
            raise RuntimeError("planner returned an invalid methodStartLine")

        breakpoint_line = int(payload["breakpointLine"])
        if breakpoint_line <= 0:
            raise RuntimeError("planner returned an invalid breakpointLine")
        if requested_line is not None and breakpoint_line != requested_line:
            raise RuntimeError(
                f"planner did not honor requested line {requested_line}; returned breakpointLine={breakpoint_line}"
            )

        matches = resolve_from_index(source_index, payload["resolvedFqcn"], payload["methodName"])
        if not matches:
            raise RuntimeError("planner returned class or method not present in source index")

        return DebugPlan(
            host=host,
            port=port,
            class_name=str(payload["className"]),
            method_name=str(payload["methodName"]),
            resolved_fqcn=str(payload["resolvedFqcn"]),
            source_file_path=str(payload["sourceFilePath"]),
            source_file_name=str(payload["sourceFileName"]),
            method_start_line=method_start_line,
            breakpoint_line=breakpoint_line,
            reasoning_summary=str(payload["reasoningSummary"]),
        )

    def _extract_requested_line(self, user_request: str) -> int | None:
        patterns = [
            r"\bline\s+(\d+)\b",
            r"\bat\s+line\s+(\d+)\b",
            r"\bsource\s+line\s+(\d+)\b",
        ]
        for pattern in patterns:
            match = re.search(pattern, user_request, flags=re.IGNORECASE)
            if match:
                return int(match.group(1))
        return None
