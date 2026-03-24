import json
from agents import Agent, Runner
from app.config import settings
from app.models.schemas import (
    LogEntry, ParseResult, ClassifyResult,
    Pattern, PatternResult, RootCause, RootCauseResult,
    SeverityResult, SeverityLevel,
)

_agent = Agent(
    name="log-analyzer",
    model=settings.model,
    instructions="You are an expert log analysis assistant. Always follow the output format requested.",
)


def _ask(prompt: str) -> str:
    """Helper: send a prompt to the agent and return text response."""
    result = Runner.run_sync(_agent, prompt)
    return result.final_output.strip()


def _ask_json(prompt: str) -> dict:
    """Helper: send a prompt expecting a JSON response."""
    result = _ask(prompt + "\n\nRespond ONLY with valid JSON. No explanation, no markdown.")
    # Strip markdown fences if present
    result = result.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(result)


# ── Step 1: Parse ────────────────────────────────────────────────────────────

def step_parse(raw_log: str) -> ParseResult:
    """Parse raw log text into structured entries."""
    lines = [l for l in raw_log.splitlines() if l.strip()]
    entries = []

    for i, line in enumerate(lines, start=1):
        entries.append(LogEntry(line_number=i, raw=line))

    return ParseResult(total_lines=len(lines), entries=entries)


# ── Step 2: Classify ─────────────────────────────────────────────────────────

def step_classify(parse_result: ParseResult) -> ClassifyResult:
    """Use Claude to classify each log entry by level."""
    sample = "\n".join(e.raw for e in parse_result.entries[:200])  # cap to 200 lines

    prompt = f"""You are a log analysis expert.

Classify each of the following log lines. For each line, determine:
- level: one of ERROR, WARN, INFO, or OTHER
- message: a short clean description of what happened (max 20 words)

Log lines:
{sample}

Return a JSON object with this exact shape:
{{
  "entries": [
    {{"line_number": 1, "raw": "...", "level": "ERROR", "message": "..."}}
  ]
}}
"""
    data = _ask_json(prompt)
    classified = [LogEntry(**e) for e in data["entries"]]

    errors = [e for e in classified if e.level == "ERROR"]
    warnings = [e for e in classified if e.level == "WARN"]

    return ClassifyResult(
        error_count=len(errors),
        warn_count=len(warnings),
        info_count=sum(1 for e in classified if e.level == "INFO"),
        other_count=sum(1 for e in classified if e.level == "OTHER"),
        errors=errors,
        warnings=warnings,
    )


# ── Step 3: Pattern Detection ─────────────────────────────────────────────────

def step_detect_patterns(classify_result: ClassifyResult) -> PatternResult:
    """Find recurring patterns and anomalies in errors and warnings."""
    entries = classify_result.errors + classify_result.warnings
    if not entries:
        return PatternResult(patterns=[], anomalies=["No errors or warnings found."])

    log_text = "\n".join(f"[{e.level}] {e.message or e.raw}" for e in entries)

    prompt = f"""You are a log analysis expert detecting patterns in system logs.

Analyze these log entries and identify:
1. Recurring patterns (same error appearing multiple times)
2. Anomalies (unusual or unexpected behavior)

Log entries:
{log_text}

Return JSON with this shape:
{{
  "patterns": [
    {{"pattern": "...", "occurrences": 3, "description": "..."}}
  ],
  "anomalies": ["...", "..."]
}}
"""
    data = _ask_json(prompt)
    return PatternResult(
        patterns=[Pattern(**p) for p in data.get("patterns", [])],
        anomalies=data.get("anomalies", []),
    )


# ── Step 4: Root Cause Analysis ───────────────────────────────────────────────

def step_root_cause(pattern_result: PatternResult) -> RootCauseResult:
    """Reason about likely root causes from detected patterns."""
    if not pattern_result.patterns and not pattern_result.anomalies:
        return RootCauseResult(root_causes=[])

    patterns_text = "\n".join(
        f"- {p.pattern} ({p.occurrences}x): {p.description}"
        for p in pattern_result.patterns
    )
    anomalies_text = "\n".join(f"- {a}" for a in pattern_result.anomalies)

    prompt = f"""You are a senior DevOps engineer performing root cause analysis.

Given these detected patterns and anomalies from system logs, identify the most likely root causes.

Patterns:
{patterns_text or "None"}

Anomalies:
{anomalies_text or "None"}

For each root cause, identify:
- The core issue
- The likely underlying cause
- Which system components are likely affected

Return JSON with this shape:
{{
  "root_causes": [
    {{
      "issue": "...",
      "likely_cause": "...",
      "affected_components": ["...", "..."]
    }}
  ]
}}
"""
    data = _ask_json(prompt)
    return RootCauseResult(
        root_causes=[RootCause(**r) for r in data.get("root_causes", [])]
    )


# ── Step 5: Severity Assessment ───────────────────────────────────────────────

def step_assess_severity(
    classify_result: ClassifyResult,
    pattern_result: PatternResult,
    root_cause_result: RootCauseResult,
) -> SeverityResult:
    """Score the overall system health and assign severity level."""
    prompt = f"""You are a system reliability engineer assessing the health of a system.

Log statistics:
- Errors: {classify_result.error_count}
- Warnings: {classify_result.warn_count}
- Info: {classify_result.info_count}

Detected patterns: {len(pattern_result.patterns)}
Anomalies found: {len(pattern_result.anomalies)}
Root causes identified: {len(root_cause_result.root_causes)}

Root causes:
{chr(10).join(f"- {r.issue}: {r.likely_cause}" for r in root_cause_result.root_causes) or "None"}

Based on this data:
1. Assign a severity level: HEALTHY, WARNING, or CRITICAL
2. Give a health score from 0 (worst) to 100 (best)
3. Explain your reasoning briefly
4. List the top 3 most urgent issues to fix

Return JSON with this shape:
{{
  "level": "WARNING",
  "score": 65,
  "reasoning": "...",
  "top_issues": ["...", "...", "..."]
}}
"""
    data = _ask_json(prompt)
    return SeverityResult(
        level=SeverityLevel(data["level"]),
        score=data["score"],
        reasoning=data["reasoning"],
        top_issues=data.get("top_issues", []),
    )


# ── Step 6: Generate Summary ──────────────────────────────────────────────────

def step_generate_summary(
    parse_result: ParseResult,
    classify_result: ClassifyResult,
    severity_result: SeverityResult,
    root_cause_result: RootCauseResult,
) -> str:
    """Generate a final human-readable summary of the analysis."""
    prompt = f"""You are a technical writer summarizing a log analysis report.

Write a concise, clear summary (3-5 sentences) for a developer.

Facts:
- Total log lines analyzed: {parse_result.total_lines}
- Errors: {classify_result.error_count}, Warnings: {classify_result.warn_count}
- System health: {severity_result.level} (score: {severity_result.score}/100)
- Top issues: {", ".join(severity_result.top_issues)}
- Root causes found: {len(root_cause_result.root_causes)}

Write a plain English summary. Be direct. No bullet points. Just a paragraph.
"""
    return _ask(prompt)
