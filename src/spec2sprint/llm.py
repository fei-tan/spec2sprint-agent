from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any, Protocol


class LLMClient(Protocol):
    provider_name: str

    def complete_json(self, schema_name: str, system: str, user: str) -> dict[str, Any]:
        """Return a JSON-compatible dictionary for the requested schema."""


class RuleBasedLLM:
    """Deterministic local model used for offline reproducibility.

    The public workflow is intentionally identical to an LLM-backed provider:
    agents still exchange prompts and JSON artifacts, while this provider makes
    the repository runnable without network access or API keys.
    """

    provider_name = "rule-based"

    def complete_json(self, schema_name: str, system: str, user: str) -> dict[str, Any]:
        _ = system
        if schema_name == "problem_brief":
            return _brief_from_text(user)
        if schema_name == "implementation_plan":
            return _plan_from_context(_load_json(user))
        if schema_name == "risk_register":
            return _risks_from_context(_load_json(user))
        if schema_name == "test_plan":
            return _tests_from_context(_load_json(user))
        if schema_name == "plan_review":
            return _review_from_context(_load_json(user))
        if schema_name == "planner_revision":
            return _revision_from_context(_load_json(user))
        raise ValueError(f"Unsupported schema: {schema_name}")


class OpenAICompatibleLLM:
    """Small OpenAI-compatible JSON client implemented with the standard library."""

    provider_name = "openai-compatible"

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: int = 60,
    ) -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        self.base_url = (base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.timeout = timeout
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is required when provider='openai'.")

    def complete_json(self, schema_name: str, system: str, user: str) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"{system}\n\nReturn only valid JSON for schema `{schema_name}`. "
                        "Use concise rationales, not hidden chain-of-thought."
                    ),
                },
                {"role": "user", "content": user},
            ],
        }
        request = urllib.request.Request(
            url=f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc

        content = body["choices"][0]["message"]["content"]
        return _load_json(content)


def build_llm(provider: str) -> LLMClient:
    normalized = provider.strip().lower()
    if normalized in {"rule", "rules", "rule-based", "local"}:
        return RuleBasedLLM()
    if normalized in {"openai", "openai-compatible", "api"}:
        return OpenAICompatibleLLM()
    raise ValueError(f"Unknown provider: {provider}")


def _load_json(value: str) -> dict[str, Any]:
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", value, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def _brief_from_text(text: str) -> dict[str, Any]:
    lines = [line.strip(" #-\t") for line in text.splitlines() if line.strip(" #-\t")]
    goal = _first_meaningful_line(lines) or "将模糊需求转化为可执行研发计划"
    pains = _matching_lines(
        lines,
        ["痛点", "问题", "困难", "低效", "耗时", "重复", "风险", "手工", "slow", "manual", "pain", "problem"],
    )
    constraints = _matching_lines(lines, ["约束", "限制", "必须", "不能", "隐私", "安全", "within", "must", "privacy"])
    success_metrics = _matching_lines(lines, ["指标", "成功", "提升", "降低", "%", "metric", "success", "reduce", "increase"])
    target_users = _extract_users(lines)
    keywords = _keywords(text)

    if not pains:
        pains = ["需求信息分散，人工拆解任务耗时且容易遗漏风险"]
    if not constraints:
        constraints = ["需要输出可追踪、可复核、可落地的计划"]
    if not success_metrics:
        success_metrics = ["将需求拆解时间减少 50%，并让每个任务具备明确验收标准"]

    return {
        "goal": goal,
        "target_users": target_users,
        "pains": _unique(pains)[:5],
        "constraints": _unique(constraints)[:5],
        "success_metrics": _unique(success_metrics)[:5],
        "keywords": keywords[:12],
    }


def _plan_from_context(context: dict[str, Any]) -> dict[str, Any]:
    brief = context.get("brief", {})
    goal = brief.get("goal", "产品需求")
    keywords = set(brief.get("keywords", []))
    tasks = [
        {
            "task_id": "S2S-01",
            "title": "结构化需求摄取",
            "rationale": f"把 `{goal}` 中的目标、用户、痛点和约束转为稳定数据结构。",
            "acceptance_criteria": [
                "输入 Markdown 后能生成 ProblemBrief JSON",
                "缺失痛点、约束或指标时能给出默认补全项",
            ],
            "dependencies": [],
            "effort": "M",
            "owner_hint": "后端/Agent 工程",
        },
        {
            "task_id": "S2S-02",
            "title": "多 Agent 规划编排",
            "rationale": "将 Intake、Planner、Risk、Test、Critic 拆成独立角色，降低单次提示词失控风险。",
            "acceptance_criteria": [
                "每个 Agent 只读写自己的结构化产物",
                "编排器能按固定顺序传递上下文并记录轮次",
            ],
            "dependencies": ["S2S-01"],
            "effort": "M",
            "owner_hint": "Agent 工程",
        },
        {
            "task_id": "S2S-03",
            "title": "可执行任务拆解",
            "rationale": "把需求转成带依赖、验收标准和工作量的 Sprint Backlog。",
            "acceptance_criteria": [
                "每个任务包含 task_id、title、dependencies、acceptance_criteria",
                "任务依赖形成无环链路",
            ],
            "dependencies": ["S2S-02"],
            "effort": "L",
            "owner_hint": "Tech Lead",
        },
        {
            "task_id": "S2S-04",
            "title": "风险登记与缓解策略",
            "rationale": "在进入研发前暴露需求歧义、模型不稳定和隐私合规风险。",
            "acceptance_criteria": [
                "每个风险包含严重级别、触发条件和缓解动作",
                "高风险项能映射到至少一个测试或验收动作",
            ],
            "dependencies": ["S2S-03"],
            "effort": "M",
            "owner_hint": "QA/项目负责人",
        },
        {
            "task_id": "S2S-05",
            "title": "测试计划与报告生成",
            "rationale": "让产物能直接进入评审、排期和验收流程。",
            "acceptance_criteria": [
                "输出 Markdown 报告和机器可读 JSON",
                "报告包含目标、任务、风险、测试和评审分数",
            ],
            "dependencies": ["S2S-04"],
            "effort": "M",
            "owner_hint": "全栈/QA",
        },
    ]
    if keywords & {"api", "接口", "集成", "slack", "github", "jira"}:
        tasks.append(
            {
                "task_id": "S2S-06",
                "title": "外部工具集成适配",
                "rationale": "需求中出现集成关键词，需要预留 API 鉴权、重试和错误处理。",
                "acceptance_criteria": ["集成配置通过环境变量注入", "失败调用有可观察日志和降级路径"],
                "dependencies": ["S2S-05"],
                "effort": "M",
                "owner_hint": "平台工程",
            }
        )
    return {"tasks": tasks}


def _risks_from_context(context: dict[str, Any]) -> dict[str, Any]:
    brief = context.get("brief", {})
    constraints = " ".join(brief.get("constraints", []))
    metrics = brief.get("success_metrics", [])
    risks = [
        {
            "title": "需求歧义导致任务拆解偏差",
            "severity": "high",
            "trigger": "原始需求缺少清晰用户、边界或验收口径",
            "mitigation": "IntakeAgent 先抽取缺口，CriticAgent 低分时触发 PlannerAgent 修订。",
        },
        {
            "title": "模型输出格式漂移",
            "severity": "medium",
            "trigger": "LLM 返回非 JSON 或字段缺失",
            "mitigation": "所有 Agent 通过 schema_name 请求 JSON，并在 dataclass 层设置兜底值。",
        },
    ]
    if len(metrics) < 2:
        risks.append(
            {
                "title": "成功指标不足",
                "severity": "medium",
                "trigger": "输入中缺少量化指标或验收阈值",
                "mitigation": "自动追加指标澄清任务，要求在排期前补齐北极星指标和验收阈值。",
            }
        )
    if any(word in constraints.lower() for word in ["隐私", "安全", "privacy", "security"]):
        risks.append(
            {
                "title": "敏感数据处理风险",
                "severity": "high",
                "trigger": "需求涉及隐私、安全或外部 API 上下文",
                "mitigation": "默认不记录原文敏感字段，生产接入前增加脱敏和审计日志。",
            }
        )
    return {"risks": risks}


def _tests_from_context(context: dict[str, Any]) -> dict[str, Any]:
    tasks = context.get("tasks", [])
    tests = [
        {
            "name": "需求摄取单元测试",
            "level": "unit",
            "scenario": "输入一段含目标、痛点和指标的 Markdown 需求",
            "expected_result": "ProblemBrief 包含 goal、pains、constraints、success_metrics 字段。",
        },
        {
            "name": "多 Agent 编排冒烟测试",
            "level": "workflow",
            "scenario": "运行完整工作流并启用至少 2 轮评审阈值",
            "expected_result": "输出任务、风险、测试和 review 分数，且 rounds 不超过 max_rounds。",
        },
        {
            "name": "报告生成回归测试",
            "level": "regression",
            "scenario": "使用固定示例需求生成 Markdown 和 JSON",
            "expected_result": "报告包含 Sprint Backlog、Risk Register、Test Plan 和 Review 四个区块。",
        },
        {
            "name": "模型降级路径测试",
            "level": "contract",
            "scenario": "不配置 API Key，仅使用本地规则模型",
            "expected_result": "CLI 可离线完成运行，适合 CI 和 GitHub 复现。",
        },
    ]
    if len(tasks) >= 6:
        tests.append(
            {
                "name": "集成配置测试",
                "level": "integration",
                "scenario": "需求中包含外部系统集成关键词",
                "expected_result": "计划中出现外部工具集成任务，并包含鉴权与失败降级验收项。",
            }
        )
    return {"tests": tests}


def _review_from_context(context: dict[str, Any]) -> dict[str, Any]:
    brief = context.get("brief", {})
    tasks = context.get("tasks", [])
    risks = context.get("risks", [])
    tests = context.get("tests", [])
    score = 50
    gaps: list[str] = []
    suggestions: list[str] = []

    if brief.get("goal"):
        score += 8
    if len(brief.get("pains", [])) >= 1:
        score += 8
    else:
        gaps.append("缺少核心痛点")
    if len(brief.get("success_metrics", [])) >= 2:
        score += 8
    else:
        gaps.append("成功指标不够量化")
        suggestions.append("增加可衡量的效率、质量或成本指标")
    if len(tasks) >= 5:
        score += 12
    else:
        gaps.append("任务拆解粒度不足")
    if all(task.get("acceptance_criteria") for task in tasks):
        score += 8
    else:
        gaps.append("部分任务缺少验收标准")
    if len(risks) >= 3:
        score += 7
    else:
        gaps.append("风险覆盖不足")
    if len(tests) >= 4:
        score += 7
    else:
        gaps.append("测试计划覆盖不足")

    if not gaps:
        suggestions.append("计划已具备进入排期评审的完整结构")
    if "成功指标不够量化" in gaps:
        suggestions.append("让 PlannerAgent 增补指标澄清和埋点任务")
    if "风险覆盖不足" in gaps:
        suggestions.append("让 RiskAgent 增加模型、数据和集成失败场景")
    return {"score": min(score, 100), "gaps": gaps, "suggestions": _unique(suggestions)}


def _revision_from_context(context: dict[str, Any]) -> dict[str, Any]:
    tasks = list(context.get("tasks", []))
    review = context.get("review", {})
    gaps = set(review.get("gaps", []))
    existing_titles = {task.get("title") for task in tasks}

    if "成功指标不够量化" in gaps and "指标澄清与埋点设计" not in existing_titles:
        tasks.append(
            {
                "task_id": f"S2S-{len(tasks) + 1:02d}",
                "title": "指标澄清与埋点设计",
                "rationale": "低分评审发现指标不够量化，需要在研发前补齐衡量口径。",
                "acceptance_criteria": ["列出 1 个北极星指标和 3 个过程指标", "每个指标包含事件名、口径和验收阈值"],
                "dependencies": [tasks[-1]["task_id"]] if tasks else [],
                "effort": "S",
                "owner_hint": "产品/数据分析",
            }
        )
    if "风险覆盖不足" in gaps and "失败模式演练" not in existing_titles:
        tasks.append(
            {
                "task_id": f"S2S-{len(tasks) + 1:02d}",
                "title": "失败模式演练",
                "rationale": "低分评审发现风险覆盖不足，需要补充模型失败、数据缺失和集成异常场景。",
                "acceptance_criteria": ["至少覆盖 3 类失败模式", "每类失败都有降级策略和可观测日志"],
                "dependencies": [tasks[-1]["task_id"]] if tasks else [],
                "effort": "S",
                "owner_hint": "QA/平台工程",
            }
        )
    return {"tasks": tasks}


def _first_meaningful_line(lines: list[str]) -> str | None:
    for line in lines:
        if len(line) >= 6 and not line.lower().startswith(("background", "背景")):
            return line[:120]
    return lines[0][:120] if lines else None


def _matching_lines(lines: list[str], needles: list[str]) -> list[str]:
    matches = []
    lowered_needles = [needle.lower() for needle in needles]
    for line in lines:
        lowered = line.lower()
        if any(needle in lowered for needle in lowered_needles):
            matches.append(line[:160])
    return matches


def _extract_users(lines: list[str]) -> list[str]:
    matches = _matching_lines(lines, ["用户", "使用者", "团队", "面向", "user", "persona", "team"])
    if matches:
        return _unique(matches)[:4]
    return ["产品经理", "研发负责人", "QA/测试负责人"]


def _keywords(text: str) -> list[str]:
    stop_words = {"the", "and", "for", "with", "this", "that", "需要", "一个", "可以", "进行", "通过", "以及"}
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_-]+|[\u4e00-\u9fff]{2,}", text.lower())
    ranked: dict[str, int] = {}
    for token in tokens:
        if token in stop_words or len(token) > 24:
            continue
        ranked[token] = ranked.get(token, 0) + 1
    return [token for token, _ in sorted(ranked.items(), key=lambda item: (-item[1], item[0]))]


def _unique(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        normalized = " ".join(str(item).split())
        if normalized and normalized not in seen:
            result.append(normalized)
            seen.add(normalized)
    return result
