"""Parse RATS text output."""

import re
from typing import List, TypedDict


class ParsedIssue(TypedDict, total=False):
    file: str
    line: int
    column: int
    severity: str
    message: str


# file.c:10: context: [High] message
_RATS = re.compile(
    r"^(.+?):(\d+):\s*[^:]+:\s*\[(High|Medium|Low|Mixed|Note)\]\s*(.+)$",
    re.IGNORECASE,
)


def _sev(level: str) -> str:
    m = level.lower()
    if m == "high":
        return "error"
    if m == "medium":
        return "warning"
    if m == "low":
        return "warning"
    return "info"


def parse_rats_output(text: str) -> List[ParsedIssue]:
    issues: List[ParsedIssue] = []
    for line in text.splitlines():
        line = line.strip()
        m = _RATS.match(line)
        if not m:
            continue
        path, line_s, level, msg = m.groups()
        try:
            ln = int(line_s)
        except ValueError:
            ln = 0
        issues.append(
            {
                "file": path.strip(),
                "line": ln,
                "column": 0,
                "severity": _sev(level),
                "message": msg.strip()[:2000],
            }
        )
    return issues
