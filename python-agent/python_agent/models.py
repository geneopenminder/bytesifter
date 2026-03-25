from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class MethodInfo:
    name: str
    start_line: int

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "startLine": self.start_line}


@dataclass(slots=True)
class ClassInfo:
    package_name: str
    class_name: str
    fqcn: str
    file_path: str
    file_name: str
    methods: list[MethodInfo] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "packageName": self.package_name,
            "className": self.class_name,
            "fqcn": self.fqcn,
            "filePath": self.file_path,
            "fileName": self.file_name,
            "methods": [method.to_dict() for method in self.methods],
        }


@dataclass(slots=True)
class SourceIndex:
    classes: list[ClassInfo]

    def to_dict(self) -> dict[str, Any]:
        return {"classes": [entry.to_dict() for entry in self.classes]}


@dataclass(slots=True)
class ResolvedMethod:
    class_info: ClassInfo
    method_info: MethodInfo
    confidence: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "fqcn": self.class_info.fqcn,
            "filePath": self.class_info.file_path,
            "fileName": self.class_info.file_name,
            "methodName": self.method_info.name,
            "methodStartLine": self.method_info.start_line,
            "confidence": self.confidence,
        }


@dataclass(slots=True)
class DebugPlan:
    host: str
    port: int
    class_name: str
    method_name: str
    resolved_fqcn: str
    source_file_path: str
    source_file_name: str
    method_start_line: int
    breakpoint_line: int
    reasoning_summary: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "host": self.host,
            "port": self.port,
            "className": self.class_name,
            "methodName": self.method_name,
            "resolvedFqcn": self.resolved_fqcn,
            "sourceFilePath": self.source_file_path,
            "sourceFileName": self.source_file_name,
            "methodStartLine": self.method_start_line,
            "breakpointLine": self.breakpoint_line,
            "reasoningSummary": self.reasoning_summary,
        }


@dataclass(slots=True)
class BackendEvent:
    payload: dict[str, Any]


def pretty_json(data: Any) -> str:
    import json

    return json.dumps(data, indent=2, sort_keys=False)


def ensure_path(value: str | Path) -> Path:
    path = Path(value).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(path)
    return path
