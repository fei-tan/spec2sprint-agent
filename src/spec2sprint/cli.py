from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Sequence

from spec2sprint.llm import build_llm
from spec2sprint.orchestrator import Spec2SprintWorkflow
from spec2sprint.report import result_to_json, result_to_markdown


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="spec2sprint",
        description="Turn a rough product spec into a sprint-ready plan with a multi-agent workflow.",
    )
    parser.add_argument("spec", help="Path to a Markdown/text product spec.")
    parser.add_argument("--out", default="output/sprint_plan.md", help="Markdown report output path.")
    parser.add_argument("--json-out", default=None, help="Optional JSON artifact output path.")
    parser.add_argument(
        "--provider",
        default=os.getenv("SPEC2SPRINT_PROVIDER", "rule"),
        help="LLM provider: 'rule' for offline reproducibility, or 'openai' for an OpenAI-compatible API.",
    )
    parser.add_argument("--min-score", type=int, default=82, help="Reviewer score threshold before stopping revisions.")
    parser.add_argument("--max-rounds", type=int, default=3, help="Maximum review-and-revise rounds.")
    args = parser.parse_args(argv)

    spec_path = Path(args.spec)
    raw_spec = spec_path.read_text(encoding="utf-8")
    llm = build_llm(args.provider)
    workflow = Spec2SprintWorkflow(llm=llm, min_score=args.min_score, max_rounds=args.max_rounds)
    result = workflow.run(raw_spec)

    markdown_path = Path(args.out)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(result_to_markdown(result), encoding="utf-8")

    json_path = Path(args.json_out) if args.json_out else None
    if json_path:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(result_to_json(result), encoding="utf-8")

    print(f"Wrote Markdown report: {markdown_path}")
    if json_path:
        print(f"Wrote JSON artifact: {json_path}")
    print(f"Review score: {result.review.score}/100; rounds: {result.rounds}; provider: {result.provider}")
    return 0
