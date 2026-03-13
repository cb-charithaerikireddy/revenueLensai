"""
Orchestrator: Coordinates the multi-agent conversation between Finance Agent and Data Analyst Agent.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from report_registry import ReportPaths, get_report_paths, load_report_data_as_text, load_report_sql
from finance_agent import run_finance_agent
from data_analyst_agent import run_data_analyst_agent


@dataclass
class ConversationTurn:
    """A single turn in the conversation."""
    speaker: str  # "Finance Agent" or "Data Analyst"
    message: str


@dataclass
class AnalysisResult:
    """Result of a multi-agent analysis session."""
    report_id: str
    report_title: str
    conversation: list[ConversationTurn] = field(default_factory=list)
    final_summary: str = ""
    rounds: int = 0


def run_multi_agent_analysis(
    report_id: str,
    report_title: str | None = None,
    persona: str = "CFO",
    max_rounds: int = 5,
    verbose: bool = True,
    data_dir: Path | None = None,
) -> AnalysisResult:
    """
    Run a multi-agent analysis session.

    The Finance Agent views the report and asks questions.
    The Data Analyst Agent answers with data insights.
    Continues until Finance Agent provides summary or max_rounds reached.

    Args:
        report_id: Report identifier (e.g. "mrr_growth")
        report_title: Optional display title (default: derived from report_id)
        persona: Finance persona (CFO, CEO, Finance Analyst)
        max_rounds: Maximum Q&A rounds
        verbose: Print conversation as it happens
        data_dir: Optional override for data directory

    Returns:
        AnalysisResult with conversation and final summary
    """
    paths = get_report_paths(report_id, data_dir=data_dir)

    if not paths.exists():
        return AnalysisResult(
            report_id=report_id,
            report_title=report_title or report_id,
            final_summary=f"Error: No report data found for '{report_id}'. Check that {report_id}_report_data.csv exists in data/report_data/",
        )

    title = report_title or report_id.replace("_", " ").title()
    result = AnalysisResult(report_id=report_id, report_title=title)

    if verbose:
        print(f"\n{'='*60}")
        print(f"MULTI-AGENT ANALYSIS: {title}")
        print(f"Persona: {persona}")
        print(f"{'='*60}\n")

    report_context = f"Report: {title}"
    report_sql = load_report_sql(paths)
    if report_sql:
        report_context += f"\n\nReport SQL (for understanding what the data represents):\n{report_sql[:2000]}..."

    finance_history: list[dict[str, Any]] = []
    analyst_history: list[dict[str, Any]] = []
    analyst_response: str | None = None

    for round_num in range(1, max_rounds + 1):
        result.rounds = round_num

        if verbose:
            print(f"\n--- Round {round_num} ---\n")

        question, finance_history, is_done = run_finance_agent(
            paths=paths,
            conversation_history=finance_history,
            analyst_response=analyst_response,
            report_title=title,
            persona=persona,
        )

        result.conversation.append(ConversationTurn(
            speaker=f"{persona} (Finance Agent)",
            message=question,
        ))

        if verbose:
            print(f"[{persona}]:\n{question}\n")

        if is_done:
            result.final_summary = question
            if verbose:
                print("\n*** Finance Agent has concluded the analysis ***\n")
            break

        answer, analyst_history = run_data_analyst_agent(
            question=question,
            paths=paths,
            conversation_history=analyst_history,
            report_context=report_context,
        )

        result.conversation.append(ConversationTurn(
            speaker="Data Analyst",
            message=answer,
        ))

        if verbose:
            print(f"[Data Analyst]:\n{answer}\n")

        analyst_response = answer

    if not result.final_summary and result.rounds >= max_rounds:
        result.final_summary = f"(Analysis stopped after {max_rounds} rounds without conclusion)"

    return result


def print_analysis_result(result: AnalysisResult) -> None:
    """Print a formatted analysis result."""
    print(f"\n{'='*60}")
    print(f"ANALYSIS COMPLETE: {result.report_title}")
    print(f"Rounds: {result.rounds}")
    print(f"{'='*60}\n")

    print("CONVERSATION:")
    print("-" * 40)
    for turn in result.conversation:
        print(f"\n[{turn.speaker}]:")
        print(turn.message)

    if result.final_summary:
        print("\n" + "=" * 60)
        print("FINAL SUMMARY:")
        print("=" * 60)
        print(result.final_summary)


if __name__ == "__main__":
    result = run_multi_agent_analysis(
        report_id="mrr_growth",
        report_title="Net MRR Growth (Jan-Mar 2026)",
        persona="CFO",
        max_rounds=4,
        verbose=True,
    )

    if not result.conversation:
        print(f"\nError: {result.final_summary}")
