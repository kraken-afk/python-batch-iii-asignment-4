import redis as valkey_client
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.config import settings
from app.models.schemas import AnalyzeResponse, StatusResponse, TaskListResponse, TaskStatus, AnalysisReport
from app.tasks.analyze import analyze_logs_task
from app.tasks.celery_app import celery_app
from celery.result import AsyncResult

router = APIRouter(prefix="/logs", tags=["Log Analysis"])


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    summary="Upload a log file for AI analysis",
    description="Accepts a plain text log file and starts a 6-step agentic analysis workflow asynchronously.",
)
async def analyze_logs(file: UploadFile = File(..., description="Plain text log file (.log or .txt)")):
    content = await file.read()
    try:
        raw_log = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="File must be UTF-8 encoded plain text.")

    if not raw_log.strip():
        raise HTTPException(status_code=400, detail="Log file is empty.")

    task = analyze_logs_task.delay(raw_log)

    return AnalyzeResponse(
        task_id=task.id,
        message="Analysis started. Poll /logs/status/{task_id} for results.",
    )


@router.get(
    "/status/{task_id}",
    response_model=StatusResponse,
    summary="Get analysis status and results",
    description="Poll this endpoint to check progress. Returns the full report when done.",
)
def get_status(task_id: str):
    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        return StatusResponse(task_id=task_id, status=TaskStatus.PENDING)

    if result.state == "PROGRESS":
        return StatusResponse(task_id=task_id, status=TaskStatus.PROCESSING)

    if result.state == "FAILURE":
        return StatusResponse(
            task_id=task_id,
            status=TaskStatus.FAILED,
            report=AnalysisReport(status=TaskStatus.FAILED, error=str(result.result)),
        )

    if result.state == "SUCCESS":
        data = result.result
        report = AnalysisReport(**data)
        return StatusResponse(task_id=task_id, status=TaskStatus.DONE, report=report)

    return StatusResponse(task_id=task_id, status=TaskStatus.PENDING)


@router.get(
    "/ids",
    response_model=TaskListResponse,
    summary="List all task IDs",
    description="Returns every task ID that has a result stored in Valkey.",
)
def list_task_ids() -> TaskListResponse:
    r = valkey_client.from_url(settings.valkey_url)
    prefix = b"celery-task-meta-"
    ids = [
        key[len(prefix):].decode()
        for key in r.scan_iter(match="celery-task-meta-*")
    ]
    return TaskListResponse(task_ids=ids, count=len(ids))
