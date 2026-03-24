from pydantic import BaseModel
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class SeverityLevel(str, Enum):
    HEALTHY = "HEALTHY"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class LogEntry(BaseModel):
    line_number: int
    raw: str
    level: str | None = None
    message: str | None = None


class ParseResult(BaseModel):
    total_lines: int
    entries: list[LogEntry]


class ClassifyResult(BaseModel):
    error_count: int
    warn_count: int
    info_count: int
    other_count: int
    errors: list[LogEntry]
    warnings: list[LogEntry]


class Pattern(BaseModel):
    pattern: str
    occurrences: int
    description: str


class PatternResult(BaseModel):
    patterns: list[Pattern]
    anomalies: list[str]


class RootCause(BaseModel):
    issue: str
    likely_cause: str
    affected_components: list[str]


class RootCauseResult(BaseModel):
    root_causes: list[RootCause]


class SeverityResult(BaseModel):
    level: SeverityLevel
    score: int  # 0-100
    reasoning: str
    top_issues: list[str]


class AnalysisReport(BaseModel):
    status: TaskStatus
    # Step results
    parse: ParseResult | None = None
    classify: ClassifyResult | None = None
    patterns: PatternResult | None = None
    root_causes: RootCauseResult | None = None
    severity: SeverityResult | None = None
    summary: str | None = None
    # Meta
    error: str | None = None


class AnalyzeResponse(BaseModel):
    task_id: str
    message: str


class StatusResponse(BaseModel):
    task_id: str
    status: TaskStatus
    report: AnalysisReport | None = None


class TaskListResponse(BaseModel):
    task_ids: list[str]
    count: int
