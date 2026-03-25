from __future__ import annotations

from pathlib import Path

from .java_source_parser import parse_java_file
from .models import SourceIndex


def build_source_index(source_root: str | Path) -> SourceIndex:
    root = Path(source_root).expanduser().resolve()
    classes = []
    for java_file in sorted(root.rglob("*.java")):
        classes.extend(parse_java_file(java_file))
    return SourceIndex(classes=classes)

