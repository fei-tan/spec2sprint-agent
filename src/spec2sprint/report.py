from __future__ import annotations

import json

from spec2sprint.models import WorkflowResult


def result_to_json(result: WorkflowResult) -> str:
    return json.dumps(result.to_dict(), ensure_ascii=False, indent=2)


def result_to_markdown(result: WorkflowResult) -> str:
    brief = result.brief
    lines = [
        "# Spec2Sprint Agent Report",
        "",
        "## Executive Summary",
        f"- Goal: {brief.goal}",
        f"- Provider: {result.provider}",
        f"- Review score: {result.review.score}/100 after {result.rounds} round(s)",
        "",
        "## Target Users",
    ]
    lines.extend(_bullets(brief.target_users))
    lines.extend(["", "## Core Pains"])
    lines.extend(_bullets(brief.pains))
    lines.extend(["", "## Constraints"])
    lines.extend(_bullets(brief.constraints))
    lines.extend(["", "## Success Metrics"])
    lines.extend(_bullets(brief.success_metrics))
    lines.extend(["", "## Sprint Backlog"])
    for task in result.tasks:
        dependency_text = ", ".join(task.dependencies) if task.dependencies else "None"
        lines.extend(
            [
                f"### {task.task_id} · {task.title}",
                f"- Rationale: {task.rationale}",
                f"- Effort: {task.effort}",
                f"- Owner hint: {task.owner_hint}",
                f"- Dependencies: {dependency_text}",
                "- Acceptance criteria:",
            ]
        )
        lines.extend([f"  - {item}" for item in task.acceptance_criteria])
        lines.append("")
    lines.extend(["## Risk Register"])
    for risk in result.risks:
        lines.extend(
            [
                f"### {risk.title}",
                f"- Severity: {risk.severity}",
                f"- Trigger: {risk.trigger}",
                f"- Mitigation: {risk.mitigation}",
                "",
            ]
        )
    lines.extend(["## Test Plan"])
    for test in result.tests:
        lines.extend(
            [
                f"### {test.name}",
                f"- Level: {test.level}",
                f"- Scenario: {test.scenario}",
                f"- Expected result: {test.expected_result}",
                "",
            ]
        )
    lines.extend(["## Review"])
    lines.extend([f"- Score: {result.review.score}/100"])
    lines.extend(["- Gaps:"])
    lines.extend([f"  - {item}" for item in result.review.gaps] or ["  - None"])
    lines.extend(["- Suggestions:"])
    lines.extend([f"  - {item}" for item in result.review.suggestions] or ["  - None"])
    return "\n".join(lines).rstrip() + "\n"


def _bullets(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items] if items else ["- None"]
