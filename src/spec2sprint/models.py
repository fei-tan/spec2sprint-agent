from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ProblemBrief:
    goal: str
    target_users: list[str]
    pains: list[str]
    constraints: list[str]
    success_metrics: list[str]
    keywords: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SprintTask:
    task_id: str
    title: str
    rationale: str
    acceptance_criteria: list[str]
    dependencies: list[str]
    effort: str
    owner_hint: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RiskItem:
    title: str
    severity: str
    trigger: str
    mitigation: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TestCase:
    name: str
    level: str
    scenario: str
    expected_result: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ReviewResult:
    score: int
    gaps: list[str]
    suggestions: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class WorkflowResult:
    brief: ProblemBrief
    tasks: list[SprintTask]
    risks: list[RiskItem]
    tests: list[TestCase]
    review: ReviewResult
    rounds: int
    provider: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "brief": self.brief.to_dict(),
            "tasks": [task.to_dict() for task in self.tasks],
            "risks": [risk.to_dict() for risk in self.risks],
            "tests": [test.to_dict() for test in self.tests],
            "review": self.review.to_dict(),
            "rounds": self.rounds,
            "provider": self.provider,
        }
