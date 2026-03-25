from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import ClassInfo, ResolvedMethod, SourceIndex


def build_index_summary(index: SourceIndex) -> list[dict[str, Any]]:
    return [entry.to_dict() for entry in index.classes]


def resolve_from_index(index: SourceIndex, class_name: str | None, method_name: str | None) -> list[ResolvedMethod]:
    resolved: list[ResolvedMethod] = []
    for class_info in index.classes:
        class_match = class_name is None or class_info.class_name == class_name or class_info.fqcn == class_name
        if not class_match:
            continue
        for method in class_info.methods:
            if method_name is None or method.name == method_name:
                resolved.append(ResolvedMethod(class_info=class_info, method_info=method, confidence="index"))
    return resolved


def build_snippets(candidates: list[ResolvedMethod], max_chars: int = 4000) -> list[dict[str, Any]]:
    snippets: list[dict[str, Any]] = []
    budget = max_chars
    for candidate in candidates:
        path = Path(candidate.class_info.file_path)
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()
        start = max(candidate.method_info.start_line - 5, 1)
        end = min(candidate.method_info.start_line + 20, len(lines))
        snippet = "\n".join(lines[start - 1:end])
        item = {
            "fqcn": candidate.class_info.fqcn,
            "filePath": candidate.class_info.file_path,
            "methodName": candidate.method_info.name,
            "startLine": candidate.method_info.start_line,
            "snippet": snippet,
        }
        item_size = len(snippet)
        if item_size > budget:
            break
        snippets.append(item)
        budget -= item_size
    return snippets


def build_llm_context(index: SourceIndex, max_snippet_chars: int = 6000, max_classes: int = 8) -> dict[str, Any]:
    resolved = resolve_from_index(index, None, None)[:max_classes]
    snippets = build_snippets(resolved, max_chars=max_snippet_chars)
    classes = []
    for entry in index.classes[:max_classes]:
        classes.append(
            {
                "fqcn": entry.fqcn,
                "filePath": entry.file_path,
                "fileName": entry.file_name,
                "methods": [method.to_dict() for method in entry.methods],
            }
        )
    return {
        "classes": classes,
        "sourceChunks": snippets,
    }
