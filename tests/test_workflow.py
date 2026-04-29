from spec2sprint.llm import RuleBasedLLM
from spec2sprint.orchestrator import Spec2SprintWorkflow
from spec2sprint.report import result_to_json, result_to_markdown


SPEC = """
做一个面向产品经理和研发团队的 AI 需求拆解助手。
痛点：人工整理需求很耗时，验收标准经常遗漏。
约束：必须离线可运行，并支持隐私安全要求。
成功指标：需求拆解时间降低 60%。
"""


def test_workflow_generates_complete_artifacts():
    workflow = Spec2SprintWorkflow(llm=RuleBasedLLM(), min_score=82, max_rounds=3)

    result = workflow.run(SPEC)

    assert result.provider == "rule-based"
    assert result.rounds <= 3
    assert result.review.score >= 82
    assert result.brief.goal
    assert len(result.tasks) >= 5
    assert all(task.acceptance_criteria for task in result.tasks)
    assert len(result.risks) >= 3
    assert len(result.tests) >= 4


def test_reports_include_required_sections():
    workflow = Spec2SprintWorkflow(llm=RuleBasedLLM())

    result = workflow.run(SPEC)
    markdown = result_to_markdown(result)
    json_artifact = result_to_json(result)

    assert "## Sprint Backlog" in markdown
    assert "## Risk Register" in markdown
    assert "## Test Plan" in markdown
    assert "## Review" in markdown
    assert '"tasks"' in json_artifact
    assert '"review"' in json_artifact
