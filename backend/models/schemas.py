from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    project_path: str = Field(..., min_length=1)
    tools: Optional[List[str]] = None
    incremental: bool = False


class AnalyzeQueuedResponse(BaseModel):
    analysis_id: str
    status: str


class IssueOut(BaseModel):
    line: int
    column: int
    tool: str
    severity: str
    category: str
    message: str


class FileSummaryOut(BaseModel):
    file_id: str
    file_path: str
    issue_count: int
    severity_distribution: Dict[str, int]


class AnalysisDetailResponse(BaseModel):
    analysis_id: str
    status: str
    project_path: str
    timestamp: Optional[str] = None
    total_files: int
    total_issues: int
    duration_seconds: Optional[float] = None
    by_severity: Dict[str, int]
    by_tool: Dict[str, int]
    files: List[FileSummaryOut]


class AnalysisListItem(BaseModel):
    id: str
    timestamp: Optional[str]
    status: str
    total_issues: Optional[int]
    project_path: str


class HistoryPoint(BaseModel):
    analysis_id: str
    timestamp: Optional[str]
    project_path: str
    total_issues: int
    status: str
