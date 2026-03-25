from __future__ import annotations

import re
from pathlib import Path

from .models import ClassInfo, MethodInfo

PACKAGE_RE = re.compile(r"^\s*package\s+([\w.]+)\s*;", re.MULTILINE)
CLASS_RE = re.compile(r"\b(class|record|interface)\s+([A-Z]\w*)")
METHOD_RE = re.compile(
    r"^\s*(public|protected|private)?\s*(static\s+)?[\w<>\[\], ?]+\s+([a-zA-Z_]\w*)\s*\(([^;]*)\)\s*(throws\s+[^{]+)?\{",
    re.MULTILINE,
)
CONTROL_KEYWORDS = {"if", "for", "while", "switch", "catch", "try", "do", "else", "return", "new", "synchronized"}


def parse_java_file(path: str | Path) -> list[ClassInfo]:
    file_path = Path(path).expanduser().resolve()
    text = file_path.read_text(encoding="utf-8")
    package_match = PACKAGE_RE.search(text)
    package_name = package_match.group(1) if package_match else ""
    class_matches = list(CLASS_RE.finditer(text))
    method_matches = list(METHOD_RE.finditer(text))
    classes: list[ClassInfo] = []
    file_name = file_path.name
    for class_match in class_matches:
        class_name = class_match.group(2)
        fqcn = f"{package_name}.{class_name}" if package_name else class_name
        methods: list[MethodInfo] = []
        for method_match in method_matches:
            method_name = method_match.group(3)
            if method_name in CONTROL_KEYWORDS:
                continue
            start_line = _find_executable_start_line(text, method_match.start(), method_match.end())
            methods.append(MethodInfo(name=method_name, start_line=start_line))
        classes.append(
            ClassInfo(
                package_name=package_name,
                class_name=class_name,
                fqcn=fqcn,
                file_path=str(file_path),
                file_name=file_name,
                methods=methods,
            )
        )
    return classes


def _find_executable_start_line(text: str, method_start: int, method_end: int) -> int:
    lines = text.splitlines()
    declaration_line = text.count("\n", 0, method_start) + 1
    body_offset = text.find("{", method_start, method_end)
    search_line = declaration_line if body_offset == -1 else text.count("\n", 0, body_offset) + 1
    for line_number in range(search_line + 1, len(lines) + 1):
        stripped = lines[line_number - 1].strip()
        if not stripped or stripped in {"{", "}"}:
            continue
        if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("/*"):
            continue
        return line_number
    return declaration_line
