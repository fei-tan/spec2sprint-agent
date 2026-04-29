from __future__ import annotations

import json
from typing import Any

from spec2sprint.llm import LLMClient
from spec2sprint.models import ProblemBrief, ReviewResult, RiskItem, SprintTask, TestCase


class IntakeAgent:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(self, raw_spec: str) -> ProblemBrief:
        data = self.llm.complete_json(
            "problem_brief",
            "You extract product intent into a compact, reviewable project brief.",
            raw_spec,
        )
        return ProblemBrief(
            goal=_string(data.get("goal"), "将模糊需求转化为可执行研发计划"),
            target_users=_list(data.get("target_users"), ["产品经理", "研发负责人"]),
            pains=_list(data.get("pains"), ["人工需求拆解耗时且容易遗漏风险"]),
            constraints=_list(data.get("constraints"), ["输出需要可追踪、可复核"]),
            success_metrics=_list(data.get("success_metrics"), ["需求拆解时间减少 50%"]),
            keywords=_list(data.get("keywords"), []),
        )


class PlannerAgent:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(self, brief: ProblemBrief) -> list[SprintTask]:
        data = self.llm.complete_json(
            "implementation_plan",
            "You create sprint-ready engineering tasks with dependencies and acceptance criteria.",
            json.dumps({"brief": brief.to_dict()}, ensure_ascii=False),
        )
        return [_task(item, index) for index, item in enumerate(data.get("tasks", []), start=1)]

    def revise(self, brief: ProblemBrief, tasks: list[SprintTask], review: ReviewResult) -> list[SprintTask]:
        data = self.llm.complete_json(
            "planner_revision",
            "You revise a sprint plan using reviewer gaps while preserving useful existing tasks.",
            json.dumps(
                {
                    "brief": brief.to_dict(),
                    "tasks": [task.to_dict() for task in tasks],
                    "review": review.to_dict(),
                },
                ensure_ascii=False,
            ),
        )
        return [_task(item, index) for index, item in enumerate(data.get("tasks", []), start=1)]


class RiskAgent:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(self, brief: ProblemBrief, tasks: list[SprintTask]) -> list[RiskItem]:
        data = self.llm.complete_json(
            "risk_register",
            "You find delivery, product, data, and model risks before implementation starts.",
            json.dumps({"brief": brief.to_dict(), "tasks": [task.to_dict() for task in tasks]}, ensure_ascii=False),
        )
        return [_risk(item) for item in data.get("risks", [])]


class TestAgent:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(self, brief: ProblemBrief, tasks: list[SprintTask], risks: list[RiskItem]) -> list[TestCase]:
        data = self.llm.complete_json(
            "test_plan",
            "You design pragmatic tests that verify the agent workflow and generated deliverables.",
            json.dumps(
                {
                    "brief": brief.to_dict(),
                    "tasks": [task.to_dict() for task in tasks],
                    "risks": [risk.to_dict() for risk in risks],
                },
                ensure_ascii=False,
            ),
        )
        return [_test(item) for item in data.get("tests", [])]


class CriticAgent:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def run(
        self,
        brief: ProblemBrief,
        tasks: list[SprintTask],
        risks: list[RiskItem],
        tests: list[TestCase],
    ) -> ReviewResult:
        data = self.llm.complete_json(
            "plan_review",
            "You score whether the plan is complete enough for sprint planning and request revisions if needed.",
            json.dumps(
                {
                    "brief": brief.to_dict(),
                    "tasks": [task.to_dict() for task in tasks],
                    "risks": [risk.to_dict() for risk in risks],
                    "tests": [test.to_dict() for test in tests],
                },
                ensure_ascii=False,
            ),
        )
        return ReviewResult(
            score=max(0, min(100, int(data.get("score", 0)))),
            gaps=_list(data.get("gaps"), []),
            suggestions=_list(data.get("suggestions"), []),
        )


def _task(data: dict[str, Any], index: int) -> SprintTask:
    return SprintTask(
        task_id=_string(data.get("task_id"), f"S2S-{index:02d}"),
        title=_string(data.get("title"), "未命名任务"),
        rationale=_string(data.get("rationale"), "该任务用于补齐交付链路。"),
        acceptance_criteria=_list(data.get("acceptance_criteria"), ["具备明确验收标准"]),
        dependencies=_list(data.get("dependencies"), []),
        effort=_string(data.get("effort"), "M"),
        owner_hint=_string(data.get("owner_hint"), "项目负责人"),
    )


def _risk(data: dict[str, Any]) -> RiskItem:
    return RiskItem(
        title=_string(data.get("title"), "未命名风险"),
        severity=_string(data.get("severity"), "medium"),
        trigger=_string(data.get("trigger"), "触发条件待补充"),
        mitigation=_string(data.get("mitigation"), "需要在评审中补充缓解策略"),
    )


def _test(data: dict[str, Any]) -> TestCase:
    return TestCase(
        name=_string(data.get("name"), "未命名测试"),
        level=_string(data.get("level"), "workflow"),
        scenario=_string(data.get("scenario"), "运行核心流程"),
        expected_result=_string(data.get("expected_result"), "输出符合预期"),
    )


def _string(value: Any, fallback: str) -> str:
    if value is None:
        return fallback
    normalized = " ".join(str(value).split())
    return normalized or fallback


def _list(value: Any, fallback: list[str]) -> list[str]:
    if value is None:
        return fallback
    if isinstance(value, str):
        items = [value]
    else:
        try:
            items = list(value)
        except TypeError:
            items = [value]
    cleaned = [" ".join(str(item).split()) for item in items if " ".join(str(item).split())]
    return cleaned or fallback
