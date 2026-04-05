import csv
import io
import json
import uuid
from functools import partial
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from fastapi.responses import Response, StreamingResponse

from database import get_connection, init_db
from core.analyzer import run_analysis
from models.schemas import (
    AnalysisDetailResponse,
    AnalysisListItem,
    AnalyzeQueuedResponse,
    AnalyzeRequest,
    FileSummaryOut,
    HistoryPoint,
    IssueOut,
)

router = APIRouter(prefix="/api", tags=["analysis"])


def _resolve_project_path(raw: str) -> str:
    from pathlib import Path

    p = Path(raw.strip()).expanduser()
    try:
        if p.exists():
            return str(p.resolve())
    except OSError:
        pass
    return raw.strip()


@router.post("/analyze", response_model=AnalyzeQueuedResponse)
def start_analysis(body: AnalyzeRequest, background_tasks: BackgroundTasks):
    init_db()
    tools = body.tools if body.tools else ["gcc", "cppcheck"]
    tools_sorted = sorted({t.lower().strip() for t in tools if t.strip()})
    tools_blob = json.dumps(tools_sorted)
    resolved = _resolve_project_path(body.project_path)
    aid = str(uuid.uuid4())
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO analysis_runs (id, project_path, status, total_files, total_issues, tools_used)
            VALUES (?, ?, 'queued', 0, 0, ?)
            """,
            (aid, resolved, tools_blob),
        )
        conn.commit()
    background_tasks.add_task(
        partial(
            run_analysis,
            aid,
            resolved,
            tools,
            body.incremental,
        )
    )
    return AnalyzeQueuedResponse(analysis_id=aid, status="queued")


def _analysis_row(conn, aid: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, project_path, timestamp, status, total_files, total_issues, duration_seconds
        FROM analysis_runs WHERE id = ?
        """,
        (aid,),
    )
    return cur.fetchone()


@router.get("/analyses", response_model=List[AnalysisListItem])
def list_analyses():
    init_db()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, timestamp, status, total_issues, project_path
            FROM analysis_runs ORDER BY timestamp DESC LIMIT 50
            """
        )
        rows = cur.fetchall()
    return [
        AnalysisListItem(
            id=r["id"],
            timestamp=r["timestamp"],
            status=r["status"],
            total_issues=r["total_issues"],
            project_path=r["project_path"],
        )
        for r in rows
    ]


@router.get("/history", response_model=List[HistoryPoint])
def history(limit: int = Query(40, ge=1, le=200)):
    init_db()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id AS analysis_id, timestamp, project_path, total_issues, status
            FROM analysis_runs
            WHERE status = 'completed' AND total_issues IS NOT NULL
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = cur.fetchall()
    return [
        HistoryPoint(
            analysis_id=r["analysis_id"],
            timestamp=r["timestamp"],
            project_path=r["project_path"],
            total_issues=r["total_issues"] or 0,
            status=r["status"],
        )
        for r in rows
    ]


@router.get("/analysis/{analysis_id}", response_model=AnalysisDetailResponse)
def get_analysis(analysis_id: str):
    init_db()
    with get_connection() as conn:
        row = _analysis_row(conn, analysis_id)
        if not row:
            raise HTTPException(status_code=404, detail="Analysis not found")
        cur = conn.cursor()
        cur.execute(
            "SELECT id, file_path FROM files WHERE analysis_id = ?",
            (analysis_id,),
        )
        file_rows = cur.fetchall()
        cur.execute(
            """
            SELECT file_id, severity, tool FROM issues WHERE analysis_id = ?
            """,
            (analysis_id,),
        )
        issue_rows = cur.fetchall()

    by_severity: dict = {}
    by_tool: dict = {}
    per_file: dict = {}
    for f in file_rows:
        per_file[f["id"]] = {"path": f["file_path"], "count": 0, "sev": {}}

    for iss in issue_rows:
        sev = iss["severity"] or "warning"
        tool = iss["tool"] or "unknown"
        by_severity[sev] = by_severity.get(sev, 0) + 1
        by_tool[tool] = by_tool.get(tool, 0) + 1
        fid = iss["file_id"]
        if fid in per_file:
            per_file[fid]["count"] += 1
            per_file[fid]["sev"][sev] = per_file[fid]["sev"].get(sev, 0) + 1

    files_out = [
        FileSummaryOut(
            file_id=fid,
            file_path=info["path"],
            issue_count=info["count"],
            severity_distribution=info["sev"],
        )
        for fid, info in sorted(per_file.items(), key=lambda x: x[1]["path"])
    ]

    return AnalysisDetailResponse(
        analysis_id=row["id"],
        status=row["status"],
        project_path=row["project_path"],
        timestamp=row["timestamp"],
        total_files=row["total_files"] or 0,
        total_issues=row["total_issues"] or 0,
        duration_seconds=row["duration_seconds"],
        by_severity=by_severity,
        by_tool=by_tool,
        files=files_out,
    )


@router.get("/analysis/{analysis_id}/files/{file_id}/issues", response_model=List[IssueOut])
def get_file_issues(
    analysis_id: str,
    file_id: str,
    tool: Optional[str] = Query(None, description="Filter by tool name"),
):
    init_db()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM files WHERE id = ? AND analysis_id = ?",
            (file_id, analysis_id),
        )
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="File not found")
        sql = """
            SELECT line_number, column_number, tool, severity, category, message
            FROM issues WHERE analysis_id = ? AND file_id = ?
        """
        params: List = [analysis_id, file_id]
        if tool:
            sql += " AND tool = ?"
            params.append(tool.strip().lower())
        sql += " ORDER BY line_number, column_number"
        cur.execute(sql, params)
        rows = cur.fetchall()
    return [
        IssueOut(
            line=r["line_number"] or 0,
            column=r["column_number"] or 0,
            tool=r["tool"],
            severity=r["severity"],
            category=r["category"],
            message=r["message"],
        )
        for r in rows
    ]


@router.get("/analysis/{analysis_id}/export")
def export_analysis(
    analysis_id: str,
    export_format: str = Query("csv", alias="format"),
):
    export_format = export_format.lower().strip()
    if export_format not in ("csv", "json"):
        raise HTTPException(status_code=400, detail="format must be csv or json")
    init_db()
    with get_connection() as conn:
        cur = conn.cursor()
        row = _analysis_row(conn, analysis_id)
        if not row:
            raise HTTPException(status_code=404, detail="Analysis not found")
        cur.execute(
            """
            SELECT f.file_path, i.line_number, i.column_number, i.tool, i.severity,
                   i.category, i.message
            FROM issues i
            JOIN files f ON f.id = i.file_id
            WHERE i.analysis_id = ?
            ORDER BY f.file_path, i.line_number, i.column_number
            """,
            (analysis_id,),
        )
        rows = cur.fetchall()

    if export_format == "json":
        data = [
            {
                "file_path": r["file_path"],
                "line": r["line_number"],
                "column": r["column_number"],
                "tool": r["tool"],
                "severity": r["severity"],
                "category": r["category"],
                "message": r["message"],
            }
            for r in rows
        ]
        body = json.dumps(data, indent=2, ensure_ascii=False)
        return Response(
            content=body,
            media_type="application/json",
            headers={
                "Content-Disposition": f'attachment; filename="analysis-{analysis_id}.json"'
            },
        )

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        ["file_path", "line", "column", "tool", "severity", "category", "message"]
    )
    for r in rows:
        w.writerow(
            [
                r["file_path"],
                r["line_number"],
                r["column_number"],
                r["tool"],
                r["severity"],
                r["category"],
                r["message"],
            ]
        )
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="analysis-{analysis_id}.csv"'
        },
    )
