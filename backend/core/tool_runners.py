"""Invoke external analyzers and normalize to issue dicts."""

import tempfile
from pathlib import Path
from typing import List, Optional

from core.parsers.cppcheck_parser import category_for_severity, parse_cppcheck_xml
from core.parsers.doxygen_parser import parse_doxygen_warnings
from core.parsers.flawfinder_parser import parse_flawfinder_csv
from core.parsers.gcc_parser import categorize_gcc_message, parse_gcc_stderr
from core.parsers.rats_parser import parse_rats_output
from core.tools import run_command


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def _norm_path(fpath: str, rel_default: str, project_root: Path) -> str:
    if not fpath:
        return rel_default
    p = Path(fpath)
    if p.is_absolute():
        try:
            return str(p.resolve().relative_to(project_root.resolve()))
        except ValueError:
            return rel_default
    return fpath


def categorize_clang_message(message: str) -> str:
    m = message.lower()
    if "security" in m or "taint" in m or "overflow" in m or "uninitialized" in m:
        return "security"
    if "dead" in m or "unused" in m:
        return "style"
    return "correctness"


def run_gcc_on_file(c_file: Path, project_root: Path) -> List[dict]:
    cmd = [
        "gcc",
        "-Wall",
        "-Wextra",
        "-Wpedantic",
        "-fsyntax-only",
        str(c_file),
    ]
    _, _out, err = run_command(cmd, cwd=str(project_root))
    rel_default = _rel(c_file, project_root)
    issues = []
    for item in parse_gcc_stderr(err, rel_default):
        fpath = _norm_path(item.get("file") or "", rel_default, project_root)
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": item.get("column", 0),
                "tool": "gcc",
                "severity": item.get("severity", "warning"),
                "category": categorize_gcc_message(item.get("message", "")),
                "message": item.get("message", ""),
            }
        )
    return issues


def run_cppcheck_on_file(src: Path, project_root: Path) -> List[dict]:
    cmd = [
        "cppcheck",
        "--xml",
        "--xml-version=2",
        "--enable=warning,style,performance,portability",
        "--quiet",
        str(src),
    ]
    _, _out, err = run_command(cmd, cwd=str(project_root), timeout=180)
    rel_default = _rel(src, project_root)
    issues = []
    for item in parse_cppcheck_xml(err):
        raw = item.get("file") or ""
        fpath = _norm_path(raw, rel_default, project_root) if raw else rel_default
        sev = item.get("severity", "warning")
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": item.get("column", 0),
                "tool": "cppcheck",
                "severity": sev,
                "category": category_for_severity(sev),
                "message": item.get("message", ""),
            }
        )
    return issues


def run_clang_analyze_on_file(c_file: Path, project_root: Path, clang_cmd: str) -> List[dict]:
    rel_default = _rel(c_file, project_root)
    cmd = [
        clang_cmd,
        "-Wall",
        "-Wextra",
        "--analyze",
        "-Xclang",
        "-analyzer-output=text",
        "-fno-color-diagnostics",
        "-c",
        str(c_file),
    ]
    _, _out, err = run_command(cmd, cwd=str(project_root), timeout=180)
    if "error:" not in err.lower() and "warning:" not in err.lower():
        cmd2 = [clang_cmd, "--analyze", str(c_file)]
        _, _out2, err2 = run_command(cmd2, cwd=str(project_root), timeout=180)
        if err2.strip():
            err = err2
    issues = []
    for item in parse_gcc_stderr(err, rel_default):
        fpath = _norm_path(item.get("file") or "", rel_default, project_root)
        sev = item.get("severity", "warning")
        if sev == "note":
            sev = "info"
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": item.get("column", 0),
                "tool": "clang",
                "severity": sev,
                "category": categorize_clang_message(item.get("message", "")),
                "message": item.get("message", ""),
            }
        )
    return issues


def run_flawfinder_on_file(src: Path, project_root: Path) -> List[dict]:
    cmd = ["flawfinder", "--csv", "--quiet", str(src)]
    code, out, err = run_command(cmd, cwd=str(project_root), timeout=120)
    text = out or err
    rel_default = _rel(src, project_root)
    issues = []
    for item in parse_flawfinder_csv(text):
        fpath = _norm_path(item.get("file") or "", rel_default, project_root)
        sev = item.get("severity", "warning")
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": item.get("column", 0),
                "tool": "flawfinder",
                "severity": sev,
                "category": "security",
                "message": item.get("message", ""),
            }
        )
    return issues


def run_rats_on_file(src: Path, project_root: Path) -> List[dict]:
    cmd = ["rats", str(src)]
    code, out, err = run_command(cmd, cwd=str(project_root), timeout=120)
    text = out + "\n" + err
    rel_default = _rel(src, project_root)
    issues = []
    for item in parse_rats_output(text):
        fpath = _norm_path(item.get("file") or "", rel_default, project_root)
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": item.get("column", 0),
                "tool": "rats",
                "severity": item.get("severity", "warning"),
                "category": "security",
                "message": item.get("message", ""),
            }
        )
    return issues


def run_splint_on_file(c_file: Path, project_root: Path) -> List[dict]:
    cmd = ["splint", str(c_file)]
    _, _out, err = run_command(cmd, cwd=str(project_root), timeout=120)
    rel_default = _rel(c_file, project_root)
    issues = []
    for item in parse_gcc_stderr(err, rel_default):
        fpath = _norm_path(item.get("file") or "", rel_default, project_root)
        sev = item.get("severity", "warning")
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": item.get("column", 0),
                "tool": "splint",
                "severity": sev,
                "category": "correctness",
                "message": item.get("message", ""),
            }
        )
    return issues


def run_doxygen_project(project_root: Path) -> List[dict]:
    root = project_root.resolve()
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        warnlog = td_path / "doxygen_warn.log"
        outdir = td_path / "out"
        outdir.mkdir()
        # Escape backslashes for Doxyfile on Windows; POSIX fine
        inp = str(root).replace("\\", "/")
        doxy = td_path / "Doxyfile"
        doxy.write_text(
            "\n".join(
                [
                    "PROJECT_NAME = c_analyzer_scan",
                    f"OUTPUT_DIRECTORY = {outdir.as_posix()}",
                    f"INPUT = {inp}",
                    "RECURSIVE = YES",
                    "FILE_PATTERNS = *.c *.h",
                    "EXTENSION_MAPPING = c=C h=C",
                    "QUIET = YES",
                    "WARNINGS = YES",
                    "WARN_AS_ERROR = NO",
                    "WARN_IF_UNDOCUMENTED = YES",
                    "WARN_NO_PARAMDOC = YES",
                    "WARN_IF_DOC_ERROR = YES",
                    f"WARN_LOGFILE = {warnlog.as_posix()}",
                    "GENERATE_HTML = NO",
                    "GENERATE_LATEX = NO",
                    "GENERATE_XML = NO",
                    "HAVE_DOT = NO",
                ]
            ),
            encoding="utf-8",
        )
        run_command(["doxygen", str(doxy)], cwd=str(root), timeout=300)
        text = warnlog.read_text(encoding="utf-8", errors="replace") if warnlog.is_file() else ""
    issues = []
    for item in parse_doxygen_warnings(text, root):
        fpath = item.get("file") or ""
        if not fpath:
            fpath = "."
        issues.append(
            {
                "file": fpath,
                "line": item.get("line", 0),
                "column": 0,
                "tool": "doxygen",
                "severity": item.get("severity", "warning"),
                "category": "documentation",
                "message": item.get("message", ""),
            }
        )
    return issues
