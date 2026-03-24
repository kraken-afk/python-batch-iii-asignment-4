from app.tasks.celery_app import celery_app
from app.agents.analyzer import (
    step_parse,
    step_classify,
    step_detect_patterns,
    step_root_cause,
    step_assess_severity,
    step_generate_summary,
)


@celery_app.task(bind=True, name="tasks.analyze_logs")
def analyze_logs_task(self, raw_log: str) -> dict:
    """
    Agentic workflow — runs 6 steps sequentially.
    Each step's output feeds into the next.
    """
    report = {}

    # Step 1: Parse
    self.update_state(state="PROGRESS", meta={"step": "1/6 - Parsing logs"})
    parse_result = step_parse(raw_log)
    report["parse"] = parse_result.model_dump()

    # Step 2: Classify
    self.update_state(state="PROGRESS", meta={"step": "2/6 - Classifying entries"})
    classify_result = step_classify(parse_result)
    report["classify"] = classify_result.model_dump()

    # Step 3: Pattern Detection
    self.update_state(state="PROGRESS", meta={"step": "3/6 - Detecting patterns"})
    pattern_result = step_detect_patterns(classify_result)
    report["patterns"] = pattern_result.model_dump()

    # Step 4: Root Cause Analysis
    self.update_state(state="PROGRESS", meta={"step": "4/6 - Analyzing root causes"})
    root_cause_result = step_root_cause(pattern_result)
    report["root_causes"] = root_cause_result.model_dump()

    # Step 5: Severity Assessment
    self.update_state(state="PROGRESS", meta={"step": "5/6 - Assessing severity"})
    severity_result = step_assess_severity(classify_result, pattern_result, root_cause_result)
    report["severity"] = severity_result.model_dump()

    # Step 6: Generate Summary
    self.update_state(state="PROGRESS", meta={"step": "6/6 - Generating summary"})
    summary = step_generate_summary(parse_result, classify_result, severity_result, root_cause_result)
    report["summary"] = summary

    report["status"] = "done"
    return report
