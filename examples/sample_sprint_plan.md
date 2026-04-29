# Spec2Sprint Agent Report

## Executive Summary
- Goal: AI 需求评审助手
- Provider: rule-based
- Review score: 100/100 after 1 round(s)

## Target Users
- 示例团队计划构建一个面向产品经理、研发负责人和 QA 团队的 AI 需求评审助手。团队每周会收到大量零散需求，PRD、会议纪要和客户反馈分散在不同文档里，人工整理痛点、拆任务、识别风险通常需要半天到一天。
- 风险识别依赖团队成员经验，隐私、安全和外部 API 集成问题经常到开发后期才暴露。
- 潜在集成：后续计划接入 GitHub Issues、Jira 或 Slack，将生成的 Sprint Backlog 自动同步到团队工作流。

## Core Pains
- 示例团队计划构建一个面向产品经理、研发负责人和 QA 团队的 AI 需求评审助手。团队每周会收到大量零散需求，PRD、会议纪要和客户反馈分散在不同文档里，人工整理痛点、拆任务、识别风险通常需要半天到一天。
- 核心痛点：
- 需求信息分散，人工拆解耗时且容易遗漏依赖关系。
- 风险识别依赖团队成员经验，隐私、安全和外部 API 集成问题经常到开发后期才暴露。
- 每个需求至少输出 3 个风险项和 4 个测试场景。

## Constraints
- 风险识别依赖团队成员经验，隐私、安全和外部 API 集成问题经常到开发后期才暴露。
- 约束：
- 必须支持离线运行，不能强依赖外部模型 API。
- 如果接入 OpenAI 兼容模型，需要通过环境变量配置 API Key，不能写入代码。

## Success Metrics
- 成功指标：
- 将需求拆解和评审准备时间降低 60%。
- 让 90% 以上的任务具备明确验收标准。

## Sprint Backlog
### S2S-01 · 结构化需求摄取
- Rationale: 把 `AI 需求评审助手` 中的目标、用户、痛点和约束转为稳定数据结构。
- Effort: M
- Owner hint: 后端/Agent 工程
- Dependencies: None
- Acceptance criteria:
  - 输入 Markdown 后能生成 ProblemBrief JSON
  - 缺失痛点、约束或指标时能给出默认补全项

### S2S-02 · 多 Agent 规划编排
- Rationale: 将 Intake、Planner、Risk、Test、Critic 拆成独立角色，降低单次提示词失控风险。
- Effort: M
- Owner hint: Agent 工程
- Dependencies: S2S-01
- Acceptance criteria:
  - 每个 Agent 只读写自己的结构化产物
  - 编排器能按固定顺序传递上下文并记录轮次

### S2S-03 · 可执行任务拆解
- Rationale: 把需求转成带依赖、验收标准和工作量的 Sprint Backlog。
- Effort: L
- Owner hint: Tech Lead
- Dependencies: S2S-02
- Acceptance criteria:
  - 每个任务包含 task_id、title、dependencies、acceptance_criteria
  - 任务依赖形成无环链路

### S2S-04 · 风险登记与缓解策略
- Rationale: 在进入研发前暴露需求歧义、模型不稳定和隐私合规风险。
- Effort: M
- Owner hint: QA/项目负责人
- Dependencies: S2S-03
- Acceptance criteria:
  - 每个风险包含严重级别、触发条件和缓解动作
  - 高风险项能映射到至少一个测试或验收动作

### S2S-05 · 测试计划与报告生成
- Rationale: 让产物能直接进入评审、排期和验收流程。
- Effort: M
- Owner hint: 全栈/QA
- Dependencies: S2S-04
- Acceptance criteria:
  - 输出 Markdown 报告和机器可读 JSON
  - 报告包含目标、任务、风险、测试和评审分数

### S2S-06 · 外部工具集成适配
- Rationale: 需求中出现集成关键词，需要预留 API 鉴权、重试和错误处理。
- Effort: M
- Owner hint: 平台工程
- Dependencies: S2S-05
- Acceptance criteria:
  - 集成配置通过环境变量注入
  - 失败调用有可观察日志和降级路径

## Risk Register
### 需求歧义导致任务拆解偏差
- Severity: high
- Trigger: 原始需求缺少清晰用户、边界或验收口径
- Mitigation: IntakeAgent 先抽取缺口，CriticAgent 低分时触发 PlannerAgent 修订。

### 模型输出格式漂移
- Severity: medium
- Trigger: LLM 返回非 JSON 或字段缺失
- Mitigation: 所有 Agent 通过 schema_name 请求 JSON，并在 dataclass 层设置兜底值。

### 敏感数据处理风险
- Severity: high
- Trigger: 需求涉及隐私、安全或外部 API 上下文
- Mitigation: 默认不记录原文敏感字段，生产接入前增加脱敏和审计日志。

## Test Plan
### 需求摄取单元测试
- Level: unit
- Scenario: 输入一段含目标、痛点和指标的 Markdown 需求
- Expected result: ProblemBrief 包含 goal、pains、constraints、success_metrics 字段。

### 多 Agent 编排冒烟测试
- Level: workflow
- Scenario: 运行完整工作流并启用至少 2 轮评审阈值
- Expected result: 输出任务、风险、测试和 review 分数，且 rounds 不超过 max_rounds。

### 报告生成回归测试
- Level: regression
- Scenario: 使用固定示例需求生成 Markdown 和 JSON
- Expected result: 报告包含 Sprint Backlog、Risk Register、Test Plan 和 Review 四个区块。

### 模型降级路径测试
- Level: contract
- Scenario: 不配置 API Key，仅使用本地规则模型
- Expected result: CLI 可离线完成运行，适合 CI 和 GitHub 复现。

### 集成配置测试
- Level: integration
- Scenario: 需求中包含外部系统集成关键词
- Expected result: 计划中出现外部工具集成任务，并包含鉴权与失败降级验收项。

## Review
- Score: 100/100
- Gaps:
  - None
- Suggestions:
  - 计划已具备进入排期评审的完整结构
