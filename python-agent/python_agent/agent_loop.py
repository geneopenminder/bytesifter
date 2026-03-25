from __future__ import annotations

import re
from typing import Any

from .debugger_client import DebuggerClient
from .planner import Planner
from .source_indexer import build_source_index


class AgentLoop:
    def __init__(self, planner: Planner, debugger_client: DebuggerClient, verbose: bool = False) -> None:
        self.planner = planner
        self.debugger_client = debugger_client
        self.verbose = verbose
        self._source_index = None

    def load(self, source_root: str) -> None:
        self._source_index = build_source_index(source_root)
        if self.verbose:
            print(f"Indexed classes: {len(self._source_index.classes)}")

    def run_request(self, user_request: str) -> dict[str, Any]:
        if self._source_index is None:
            raise RuntimeError("agent loop not loaded")

        source_index = self._source_index
        if self.verbose:
            print(f"Planning request: {user_request}")
        plan = self.planner.plan(user_request, source_index)
        if self.verbose:
            print(f"JDWP endpoint: {plan.host}:{plan.port}")
            print(
                f"Resolved method: {plan.resolved_fqcn}.{plan.method_name}:"
                f"methodStartLine={plan.method_start_line} breakpointLine={plan.breakpoint_line}"
            )

        self.debugger_client.start()
        breakpoint_id = None
        try:
            self.debugger_client.attach(plan.host, plan.port)
            breakpoint_response = self.debugger_client.set_breakpoint(
                class_name=plan.resolved_fqcn,
                method_name=plan.method_name,
                line=plan.breakpoint_line,
                auto_remove_after_hit=False,
            )
            breakpoint_id = str(breakpoint_response["breakpointId"])
            event = self.debugger_client.wait_for_event(timeout=90)
            selection = self._extract_value_selection(user_request)
            breakpoint_result = self._collect_breakpoint_result(event, selection)
            self.debugger_client.remove_breakpoint(breakpoint_id)
            self.debugger_client.resume()
            result = {
                "status": "ok",
                "request": user_request,
                "plan": plan.to_dict(),
                "breakpointResult": breakpoint_result,
            }
            return result
        finally:
            try:
                self.debugger_client.close()
            except Exception:
                self.debugger_client.stop()

    def _collect_breakpoint_result(self, event: dict[str, Any], selections: list[dict[str, str]] | None) -> dict[str, Any]:
        result = {
            "threadName": event["threadName"],
            "className": event["className"],
            "methodName": event["methodName"],
            "sourceFile": event["sourceFile"],
            "line": event["line"],
        }
        if selections is None:
            result["arguments"] = self.debugger_client.list_arguments()["arguments"]
            result["variables"] = self.debugger_client.list_variables()["variables"]
            result["stackTrace"] = self.debugger_client.get_stack_trace(20)["stackTrace"]
            return result

        requested_values = self._read_requested_values(selections)
        result["requestedValues"] = requested_values
        if len(requested_values) == 1:
            result["requestedValue"] = requested_values[0]
        return result

    def _read_requested_values(self, selections: list[dict[str, str]]) -> list[dict[str, Any]]:
        arguments: dict[str, Any] | None = None
        variables: dict[str, Any] | None = None
        requested_values: list[dict[str, Any]] = []

        for selection in selections:
            name = selection["name"]
            scope = selection["scope"]

            if scope == "argument":
                if arguments is None:
                    arguments = self.debugger_client.list_arguments()["arguments"]
                if name not in arguments:
                    raise RuntimeError(f"Requested argument not found: {name}")
                value = arguments[name]
            elif scope == "variable":
                if variables is None:
                    variables = self.debugger_client.list_variables()["variables"]
                if name not in variables:
                    raise RuntimeError(f"Requested variable not found: {name}")
                value = variables[name]
            else:
                if variables is None:
                    variables = self.debugger_client.list_variables()["variables"]
                if arguments is None:
                    arguments = self.debugger_client.list_arguments()["arguments"]
                if name in variables:
                    value = variables[name]
                elif name in arguments:
                    value = arguments[name]
                else:
                    raise RuntimeError(f"Requested value not found: {name}")

            requested_values.append({"name": name, "scope": scope, "value": value})

        return requested_values

    def _extract_value_selection(self, user_request: str) -> list[dict[str, str]] | None:
        patterns = [
            (
                r"\b(?:read|show|get|return)\s+"
                r"([A-Za-z_]\w*(?:\s*(?:,|\band\b)\s*[A-Za-z_]\w*)*)\s+"
                r"(?:local\s+)?variables?\b",
                "variable",
            ),
            (
                r"\b(?:read|show|get|return)\s+"
                r"([A-Za-z_]\w*(?:\s*(?:,|\band\b)\s*[A-Za-z_]\w*)*)\s+"
                r"(?:arguments?|parameters?)\b",
                "argument",
            ),
            (
                r"\b(?:read|show|get|return)\s+"
                r"([A-Za-z_]\w*(?:\s*(?:,|\band\b)\s*[A-Za-z_]\w*)*)\s+"
                r"(?:local\s+)?variable\b",
                "variable",
            ),
            (
                r"\b(?:read|show|get|return)\s+"
                r"([A-Za-z_]\w*(?:\s*(?:,|\band\b)\s*[A-Za-z_]\w*)*)\s+"
                r"for\s+class\b",
                "any",
            ),
        ]
        for pattern, scope in patterns:
            match = re.search(pattern, user_request, flags=re.IGNORECASE)
            if match:
                names = self._parse_selection_names(match.group(1))
                if names:
                    return [{"name": name, "scope": scope} for name in names]
        return None

    def _parse_selection_names(self, raw_names: str) -> list[str]:
        normalized = re.sub(r"\band\b", ",", raw_names, flags=re.IGNORECASE)
        names = [part.strip() for part in normalized.split(",") if part.strip()]
        ordered_unique: list[str] = []
        for name in names:
            if not re.fullmatch(r"[A-Za-z_]\w*", name):
                return []
            if name not in ordered_unique:
                ordered_unique.append(name)
        return ordered_unique
