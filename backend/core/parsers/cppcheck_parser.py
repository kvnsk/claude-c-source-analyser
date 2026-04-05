"""Parse Cppcheck XML (version 2) from stderr."""

import xml.etree.ElementTree as ET
from typing import List, TypedDict


class ParsedIssue(TypedDict, total=False):
    file: str
    line: int
    column: int
    severity: str
    message: str


def category_for_severity(severity: str) -> str:
    s = severity.lower()
    if s in ("style", "information", "info"):
        return "style"
    if s == "performance":
        return "performance"
    if s in ("portability", "error"):
        return "correctness"
    return "correctness"


def _normalize_severity(raw: str) -> str:
    m = {
        "error": "error",
        "warning": "warning",
        "style": "style",
        "performance": "warning",
        "portability": "warning",
        "information": "info",
        "internal": "error",
    }
    return m.get((raw or "warning").lower(), "warning")


def parse_cppcheck_xml(xml_text: str) -> List[ParsedIssue]:
    """Parse Cppcheck --xml --xml-version=2 output (written to stderr)."""
    text = (xml_text or "").strip()
    if not text or "<" not in text:
        return []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return []

    errors_el = root.find("errors")
    if errors_el is not None:
        error_elems = list(errors_el.findall("error"))
    else:
        error_elems = [e for e in root.iter() if e.tag == "error"]

    issues: List[ParsedIssue] = []
    for err in error_elems:
        msg = (err.get("msg") or err.get("verbose") or "").strip()
        if not msg:
            continue
        severity = _normalize_severity(err.get("severity") or "warning")
        locs = err.findall("location")
        if not locs:
            issues.append(
                {
                    "file": "",
                    "line": 0,
                    "column": 0,
                    "severity": severity,
                    "message": msg,
                }
            )
            continue
        for loc in locs:
            path = (loc.get("file") or "").strip()
            line_s = loc.get("line")
            if not path or not line_s:
                continue
            try:
                line = int(line_s)
            except ValueError:
                continue
            col_s = loc.get("column") or "0"
            try:
                col = int(col_s)
            except ValueError:
                col = 0
            issues.append(
                {
                    "file": path,
                    "line": line,
                    "column": col,
                    "severity": severity,
                    "message": msg,
                }
            )

    return issues
