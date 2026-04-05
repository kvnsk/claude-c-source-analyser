"""Discover C sources, run analyzers (parallel), optional incremental reuse."""

import json
import logging
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from database import get_connection, init_db
from core.tools import available_analyzers, clang_binary
from core.tool_runners import (
    run_clang_analyze_on_file,
    run_cppcheck_on_file,
    run_doxygen_project,
    run_flawfinder_on_file,
    run_gcc_on_file,
    run_rats_on_file,
    run_splint_on_file,
)


def discover_source_files(project_root: Path) -> Tuple[List[Path], List[Path]]:
    """Return (c_files, h_files) as absolute paths."""
    c_files: List[Path] = []
    h_files: List[Path] = []
    skip_dirs = {".git", "node_modules", "venv", "__pycache__", "build", "dist", ".cache"}

    for p in project_root.rglob("*"):
        if not p.is_file():
            continue
        if any(part in skip_dirs for part in p.parts):
            continue
        suf = p.suffix.lower()
        if suf == ".c":
            c_files.append(p.resolve())
        elif suf == ".h":
            h_files.append(p.resolve())

    c_files.sort()
    h_files.sort()
    return c_files, h_files


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def _find_previous_run(
    root: Path, tools_set: Set[str]
) -> Tuple[Optional[str], Dict[str, Tuple[int, Optional[int]]]]:
    """Latest completed analysis for same project, same tool set, + file fingerprints."""
    target = root.resolve()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, project_path, tools_used FROM analysis_runs
            WHERE status = 'completed' ORDER BY timestamp DESC LIMIT 40
            """
        )
        for row in cur.fetchall():
            try:
                p = Path(row["project_path"]).expanduser().resolve()
            except (OSError, ValueError):
                continue
            if p != target:
                continue
            raw = row["tools_used"]
            if not raw:
                continue
            try:
                prev_tools = set(json.loads(raw))
            except json.JSONDecodeError:
                continue
            if prev_tools != tools_set:
                continue
            prev_id = row["id"]
            cur.execute(
                "SELECT file_path, file_size, mtime_ns FROM files WHERE analysis_id = ?",
                (prev_id,),
            )
            fp: Dict[str, Tuple[int, Optional[int]]] = {}
            for fr in cur.fetchall():
                fp[fr["file_path"]] = (fr["file_size"] or 0, fr["mtime_ns"])
            return prev_id, fp
    return None, {}


def _cached_issues(prev_analysis_id: str, rel: str) -> List[dict]:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT i.tool, i.severity, i.category, i.line_number, i.column_number, i.message
            FROM issues i
            JOIN files f ON f.id = i.file_id
            WHERE i.analysis_id = ? AND f.file_path = ?
            """,
            (prev_analysis_id, rel),
        )
        return [
            {
                "file": rel,
                "line": r["line_number"] or 0,
                "column": r["column_number"] or 0,
                "tool": r["tool"],
                "severity": r["severity"],
                "category": r["category"],
                "message": r["message"],
            }
            for r in cur.fetchall()
        ]


def _collect_issues_for_target(
    kind: str,
    path: Path,
    root: Path,
    tools_set: Set[str],
    avail: dict,
    clang_cmd: Optional[str],
    incremental: bool,
    prev_id: Optional[str],
    prev_fp: Dict[str, Tuple[int, Optional[int]]],
) -> List[dict]:
    rel = _rel(path, root)
    if incremental and prev_id and rel in prev_fp:
        try:
            st = path.stat()
            psz, pmt = prev_fp[rel]
            if pmt is not None and st.st_size == psz and st.st_mtime_ns == pmt:
                return _cached_issues(prev_id, rel)
        except OSError:
            pass

    issues: List[dict] = []
    if "gcc" in tools_set and avail.get("gcc") and kind == "c":
        issues.extend(run_gcc_on_file(path, root))
    if "cppcheck" in tools_set and avail.get("cppcheck"):
        issues.extend(run_cppcheck_on_file(path, root))
    if "clang" in tools_set and avail.get("clang") and clang_cmd and kind == "c":
        issues.extend(run_clang_analyze_on_file(path, root, clang_cmd))
    if "flawfinder" in tools_set and avail.get("flawfinder"):
        issues.extend(run_flawfinder_on_file(path, root))
    if "rats" in tools_set and avail.get("rats"):
        issues.extend(run_rats_on_file(path, root))
    if "splint" in tools_set and avail.get("splint") and kind == "c":
        issues.extend(run_splint_on_file(path, root))
    return issues


def run_analysis(
    analysis_id: str,
    project_path: str,
    tools: List[str],
    incremental: bool = False,
) -> None:
    init_db()
    started = time.perf_counter()
    try:
        _run_analysis_impl(analysis_id, project_path, tools, started, incremental)
    except Exception:
        logging.exception("Analysis %s failed", analysis_id)
        with get_connection() as conn:
            conn.execute(
                "UPDATE analysis_runs SET status = ?, duration_seconds = ? WHERE id = ?",
                ("failed", time.perf_counter() - started, analysis_id),
            )
            conn.commit()


def _run_analysis_impl(
    analysis_id: str,
    project_path: str,
    tools: List[str],
    started: float,
    incremental: bool,
) -> None:
    root = Path(project_path).expanduser().resolve()
    tools_set = {t.lower() for t in tools}
    avail = available_analyzers()
    clang_cmd = clang_binary()

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "UPDATE analysis_runs SET status = ? WHERE id = ?",
            ("running", analysis_id),
        )
        conn.commit()

    if not root.is_dir():
        with get_connection() as conn:
            conn.execute(
                "UPDATE analysis_runs SET status = ?, duration_seconds = ? WHERE id = ?",
                ("failed", time.perf_counter() - started, analysis_id),
            )
            conn.commit()
        return

    prev_id: Optional[str] = None
    prev_fp: Dict[str, Tuple[int, Optional[int]]] = {}
    if incremental:
        prev_id, prev_fp = _find_previous_run(root, tools_set)

    c_files, h_files = discover_source_files(root)
    all_targets: List[Tuple[str, Path]] = []
    for p in c_files:
        all_targets.append(("c", p))
    for p in h_files:
        all_targets.append(("h", p))

    all_issues: List[dict] = []
    workers = min(8, max(2, (os.cpu_count() or 4)))

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [
            ex.submit(
                _collect_issues_for_target,
                kind,
                path,
                root,
                tools_set,
                avail,
                clang_cmd,
                incremental,
                prev_id,
                prev_fp,
            )
            for kind, path in all_targets
        ]
        for fut in as_completed(futs):
            all_issues.extend(fut.result())

    if "doxygen" in tools_set and avail.get("doxygen"):
        try:
            all_issues.extend(run_doxygen_project(root))
        except Exception:
            logging.exception("Doxygen run failed")

    relpaths: Set[str] = set()
    for _, p in all_targets:
        relpaths.add(_rel(p, root))
    for iss in all_issues:
        relpaths.add(iss["file"])

    with get_connection() as conn:
        cur = conn.cursor()
        for rel in sorted(relpaths):
            abs_path = (root / rel).resolve()
            size = abs_path.stat().st_size if abs_path.is_file() else 0
            mtime_ns: Optional[int] = None
            loc = 0
            if abs_path.is_file():
                try:
                    st = abs_path.stat()
                    mtime_ns = int(st.st_mtime_ns)
                    loc = sum(1 for _ in open(abs_path, "rb"))
                except OSError:
                    loc = 0
            fid = str(uuid.uuid4())
            cur.execute(
                """
                INSERT OR REPLACE INTO files (id, analysis_id, file_path, file_size, lines_of_code, last_analyzed, mtime_ns)
                VALUES (?, ?, ?, ?, ?, datetime('now'), ?)
                """,
                (fid, analysis_id, rel, size, loc, mtime_ns),
            )

        cur.execute(
            "SELECT id, file_path FROM files WHERE analysis_id = ?",
            (analysis_id,),
        )
        file_id_by_relpath = {row["file_path"]: row["id"] for row in cur.fetchall()}

        for iss in all_issues:
            rel = iss["file"]
            fid = file_id_by_relpath.get(rel)
            if fid is None:
                fid = str(uuid.uuid4())
                cur.execute(
                    """
                    INSERT INTO files (id, analysis_id, file_path, file_size, lines_of_code, last_analyzed, mtime_ns)
                    VALUES (?, ?, ?, 0, 0, datetime('now'), NULL)
                    """,
                    (fid, analysis_id, rel),
                )
                file_id_by_relpath[rel] = fid

            iid = str(uuid.uuid4())
            cur.execute(
                """
                INSERT INTO issues (id, analysis_id, file_id, tool, severity, category, line_number, column_number, message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    iid,
                    analysis_id,
                    fid,
                    iss["tool"],
                    iss["severity"],
                    iss["category"],
                    iss["line"],
                    iss["column"],
                    iss["message"][:4000],
                ),
            )

        duration = time.perf_counter() - started
        cur.execute(
            """
            UPDATE analysis_runs SET
              status = ?,
              total_files = ?,
              total_issues = ?,
              duration_seconds = ?
            WHERE id = ?
            """,
            (
                "completed",
                len(file_id_by_relpath),
                len(all_issues),
                duration,
                analysis_id,
            ),
        )
        conn.commit()
