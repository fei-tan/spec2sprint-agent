from __future__ import annotations

from spec2sprint.agents import CriticAgent, IntakeAgent, PlannerAgent, RiskAgent, TestAgent
from spec2sprint.llm import LLMClient, RuleBasedLLM
from spec2sprint.models import WorkflowResult


class Spec2SprintWorkflow:
    """Coordinates specialist agents into a review-and-revise planning loop."""

    def __init__(self, llm: LLMClient | None = None, min_score: int = 82, max_rounds: int = 3) -> None:
        self.llm = llm or RuleBasedLLM()
        self.min_score = min_score
        self.max_rounds = max(1, max_rounds)
        self.intake = IntakeAgent(self.llm)
        self.planner = PlannerAgent(self.llm)
        self.risk = RiskAgent(self.llm)
        self.test = TestAgent(self.llm)
        self.critic = CriticAgent(self.llm)

    def run(self, raw_spec: str) -> WorkflowResult:
        brief = self.intake.run(raw_spec)
        tasks = self.planner.run(brief)
        risks = self.risk.run(brief, tasks)
        tests = self.test.run(brief, tasks, risks)
        review = self.critic.run(brief, tasks, risks, tests)
        rounds = 1

        while review.score < self.min_score and rounds < self.max_rounds:
            tasks = self.planner.revise(brief, tasks, review)
            risks = self.risk.run(brief, tasks)
            tests = self.test.run(brief, tasks, risks)
            review = self.critic.run(brief, tasks, risks, tests)
            rounds += 1

        return WorkflowResult(
            brief=brief,
            tasks=tasks,
            risks=risks,
            tests=tests,
            review=review,
            rounds=rounds,
            provider=self.llm.provider_name,
        )
