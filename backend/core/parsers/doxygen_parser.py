"""Parse Doxygen WARN_LOGFILE lines."""

import re
from pathlib import Path
from typing import List, TypedDict


class ParsedIssue(TypedDict, total=False):
    file: str
    line: int
    column: int
    severity: str
    message: str


# /path/file.c:42: warning: message
# file.c:42: warning: message
_LINE_WARN = re.compile(
    r"^(.+?):(\d+):\s*(warning|error):\s*(.+)$",
    re.IGNORECASE,
)


def parse_doxygen_warnings(log_text: str, project_root: Path) -> List[ParsedIssue]:
    issues: List[ParsedIssue] = []
    root = project_root.resolve()
    for line in log_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _LINE_WARN.match(line)
        if not m:
            if "warning:" in line.lower() or "error:" in line.lower():
                # Fallback: strip leading context
                idx = line.lower().find("warning:")
                if idx < 0:
                    idx = line.lower().find("error:")
                if idx >= 0:
                    sev = "warning" if "warning" in line[idx : idx + 10].lower() else "error"
                    rest = line[idx:].split(":", 2)
                    if len(rest) >= 3:
                        msg = rest[-1].strip()
                        issues.append(
                            {
                                "file": "",
                                "line": 0,
                                "column": 0,
                                "severity": sev,
                                "message": msg[:2000],
                            }
                        )
            continue
        path_s, line_s, sev, msg = m.groups()
        try:
            ln = int(line_s)
        except ValueError:
            ln = 0
        p = Path(path_s.strip())
        if p.is_absolute():
            try:
                rel = str(p.resolve().relative_to(root))
            except ValueError:
                rel = path_s.strip()
        else:
            rel = path_s.strip()
        issues.append(
            {
                "file": rel,
                "line": ln,
                "column": 0,
                "severity": sev.lower(),
                "message": msg.strip()[:2000],
            }
        )
    return issues
