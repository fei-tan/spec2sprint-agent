# Spec2Sprint Agent

Spec2Sprint Agent is a public, reproducible multi-agent project that turns rough product specs into sprint-ready engineering plans.

It is designed for GitHub users who want to clone the repository, run the workflow locally, inspect deterministic outputs, and optionally connect their own OpenAI-compatible model endpoint.

## What It Solves

Product teams often start from scattered PRDs, meeting notes, customer feedback, and engineering discussions. Turning those inputs into a sprint backlog is slow and inconsistent: goals are unclear, acceptance criteria are missing, dependencies are easy to overlook, and risks such as privacy, model reliability, or external API failures appear too late.

Spec2Sprint Agent automates the first planning pass and produces:

- A structured problem brief
- A sprint backlog with dependencies, effort, owner hints, and acceptance criteria
- A risk register with triggers and mitigations
- A practical test plan
- A reviewer score with gaps and revision suggestions

## Agent Workflow

The project uses a deterministic multi-agent workflow by default, so it can run without network access or API keys.

```text
Raw Spec
  -> IntakeAgent   extracts goal, users, pains, constraints, metrics
  -> PlannerAgent  creates sprint tasks and dependencies
  -> RiskAgent     identifies delivery/product/model/data risks
  -> TestAgent     creates unit/workflow/regression/contract tests
  -> CriticAgent   scores the plan and asks for revisions
  -> PlannerAgent  revises if score is below threshold
```

This creates a review-and-revise loop similar to long-chain reasoning, but the repository only stores concise structured artifacts rather than hidden chain-of-thought.

## Quick Start

```bash
cd spec2sprint-agent
python -m venv .venv
source .venv/bin/activate
pip install -e .
spec2sprint examples/feature_request.md --out output/sprint_plan.md --json-out output/sprint_plan.json
```

You can also run it without installation:

```bash
cd spec2sprint-agent
PYTHONPATH=src python -m spec2sprint examples/feature_request.md --out output/sprint_plan.md --json-out output/sprint_plan.json
```

## Optional: Use an OpenAI-Compatible Model

The default provider is `rule`, which is offline and deterministic. To use an OpenAI-compatible chat completions endpoint:

```bash
export SPEC2SPRINT_PROVIDER=openai
export OPENAI_API_KEY=your_api_key
export OPENAI_MODEL=gpt-4.1-mini
# Optional for compatible gateways:
# export OPENAI_BASE_URL=https://api.openai.com/v1
spec2sprint examples/feature_request.md --provider openai
```

## Run Tests

```bash
cd spec2sprint-agent
python -m pytest
```

The test suite verifies that the workflow creates complete artifacts, reaches the review threshold, and renders both Markdown and JSON outputs.

## Repository Structure

```text
spec2sprint-agent/
  src/spec2sprint/
    agents.py          # Specialist agents
    orchestrator.py    # Review-and-revise workflow
    llm.py             # Offline provider and OpenAI-compatible provider
    models.py          # Dataclass artifact models
    report.py          # Markdown/JSON rendering
    cli.py             # Command-line interface
  examples/
    feature_request.md        # Example product spec
    sample_sprint_plan.md     # Example Markdown output
    sample_sprint_plan.json   # Example JSON output
  tests/
    test_workflow.py   # Reproducible workflow tests
  README.md
```



## License

MIT
