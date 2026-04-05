"""Parse Flawfinder CSV output."""

import csv
import io
from typing import List, TypedDict


class ParsedIssue(TypedDict, total=False):
    file: str
    line: int
    column: int
    severity: str
    message: str


def _level_to_severity(level: str) -> str:
    try:
        n = int(level)
    except (TypeError, ValueError):
        return "warning"
    if n >= 4:
        return "error"
    if n >= 2:
        return "warning"
    return "info"


def parse_flawfinder_csv(text: str) -> List[ParsedIssue]:
    if not text or not text.strip():
        return []
    issues: List[ParsedIssue] = []
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return []
    for row in reader:
        path = (
            (row.get("File") or row.get("Filename") or row.get("file") or "")
            .strip()
        )
        if not path:
            continue
        try:
            line = int(row.get("Line") or row.get("line") or 0)
        except (TypeError, ValueError):
            line = 0
        try:
            col = int(row.get("Column") or row.get("column") or 0)
        except (TypeError, ValueError):
            col = 0
        level = str(row.get("Level") or row.get("DefaultLevel") or "2")
        sev = _level_to_severity(level)
        name = (row.get("Name") or "").strip()
        warn = (row.get("Warning") or "").strip()
        msg = f"{name}: {warn}" if name else warn
        if not msg:
            continue
        issues.append(
            {
                "file": path,
                "line": line,
                "column": col,
                "severity": sev,
                "message": msg[:2000],
            }
        )
    return issues
