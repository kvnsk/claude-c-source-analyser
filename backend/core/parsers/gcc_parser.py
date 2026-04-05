"""Parse GCC diagnostic lines from stderr."""


import re
from typing import List, TypedDict


class ParsedIssue(TypedDict, total=False):
    file: str
    line: int
    column: int
    severity: str
    message: str


_GCC_WITH_COL = re.compile(
    r"^(.+?):(\d+):(\d+):\s*(warning|error|note):\s*(.+)$",
)
_GCC_NO_COL = re.compile(
    r"^(.+?):(\d+):\s*(warning|error|note):\s*(.+)$",
)


def categorize_gcc_message(message: str) -> str:
    m = message.lower()
    if any(x in m for x in ("unused", "shadow", "suggest", "attribute")):
        return "style"
    if any(x in m for x in ("security", "buffer", "overflow")):
        return "security"
    return "correctness"


def parse_gcc_stderr(stderr: str, default_file: str) -> List[ParsedIssue]:
    """
    One diagnostic per line. Prefer file:line:col: severity (with column);
    otherwise file:line: severity. Same physical line must not be parsed twice
    (avoids false match on file:line:col: when using the no-column pattern).
    """
    issues: List[ParsedIssue] = []
    seen = set()

    for line in stderr.splitlines():
        line = line.strip()
        if not line:
            continue
        m = _GCC_WITH_COL.match(line)
        if m:
            path, line_s, col_s, sev, msg = m.groups()
            line_n, col_n = int(line_s), int(col_s)
            key = (path, line_n, col_n, sev, msg.strip())
            if key not in seen:
                seen.add(key)
                issues.append(
                    {
                        "file": path.strip(),
                        "line": line_n,
                        "column": col_n,
                        "severity": sev.lower(),
                        "message": msg.strip(),
                    }
                )
            continue
        m = _GCC_NO_COL.match(line)
        if m:
            path, line_s, sev, msg = m.groups()
            line_n = int(line_s)
            key = (path, line_n, 0, sev, msg.strip())
            if key not in seen:
                seen.add(key)
                issues.append(
                    {
                        "file": path.strip(),
                        "line": line_n,
                        "column": 0,
                        "severity": sev.lower(),
                        "message": msg.strip(),
                    }
                )

    return issues
