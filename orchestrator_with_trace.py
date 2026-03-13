"""
Orchestrator with Flow Tracing: Coordinates the multi-agent conversation with detailed logging.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from report_registry import (
    ReportPaths, get_report_paths, load_report_data_as_text, 
    load_report_sql, load_report_meta, format_report_meta_for_prompt
)
from finance_agent import run_finance_agent
from data_analyst_agent import run_data_analyst_agent
from flow_tracer import FlowTracer, FlowTrace, print_flow_step
from orchestrator import AnalysisResult, ConversationTurn


def run_traced_analysis(
    report_id: str,
    report_title: str | None = None,
    persona: str = "CFO",
    max_rounds: int = 5,
    verbose: bool = True,
    save_trace: bool = True,
    data_dir: Path | None = None,
) -> tuple[AnalysisResult, FlowTrace]:
    """
    Run a multi-agent analysis session with detailed flow tracing.

    Returns:
        Tuple of (AnalysisResult, FlowTrace)
    """
    paths = get_report_paths(report_id, data_dir=data_dir)
    
    # Determine title
    report_meta = load_report_meta(paths)
    title = report_title or (report_meta.get("title") if report_meta else None) or report_id.replace("_", " ").title()
    
    # Initialize tracer
    tracer = FlowTracer(report_id, title, persona)
    if verbose:
        tracer.add_callback(print_flow_step)
    
    # Log initialization
    tracer.log_system(
        "Analysis Started",
        f"Report: {title}\nPersona: {persona}\nMax Rounds: {max_rounds}",
        report_id=report_id,
    )
    
    if not paths.exists():
        error_msg = f"No report data found for '{report_id}'"
        tracer.log_error(error_msg, "Report data missing")
        result = AnalysisResult(
            report_id=report_id,
            report_title=title,
            final_summary=f"Error: {error_msg}",
        )
        trace = tracer.complete(result.final_summary, 0)
        return result, trace
    
    # Log data loading
    tracer.log_system(
        "Loading Data",
        f"Report data: {paths.report_data_csv}\n"
        f"Report query: {paths.report_query_sql}\n"
        f"Report meta: {paths.report_meta_json}\n"
        f"Base data dir: {paths.base_data_dir}",
    )
    
    # Load report context
    report_data_text = load_report_data_as_text(paths)
    tracer.log_system(
        "Report Data Loaded",
        report_data_text[:1000] + "..." if len(report_data_text) > 1000 else report_data_text,
    )
    
    report_sql = load_report_sql(paths)
    if report_sql:
        tracer.log_system(
            "Report SQL Loaded",
            report_sql[:500] + "..." if len(report_sql) > 500 else report_sql,
        )
    
    if report_meta:
        meta_text = format_report_meta_for_prompt(report_meta)
        tracer.log_system("Report Metadata Loaded", meta_text)
    
    # Prepare result
    result = AnalysisResult(report_id=report_id, report_title=title)
    
    # Prepare context for data analyst
    report_context = f"Report: {title}"
    if report_sql:
        report_context += f"\n\nReport SQL:\n{report_sql[:2000]}..."
    
    finance_history: list[dict[str, Any]] = []
    analyst_history: list[dict[str, Any]] = []
    analyst_response: str | None = None
    
    tracer.log_system("Starting Conversation", f"Beginning {max_rounds} round(s) of Q&A")
    
    for round_num in range(1, max_rounds + 1):
        result.rounds = round_num
        tracer.log_system(f"Round {round_num}", f"Starting round {round_num} of {max_rounds}")
        
        # Finance Agent asks a question
        tracer.start_step()
        question, finance_history, is_done = run_finance_agent(
            paths=paths,
            conversation_history=finance_history,
            analyst_response=analyst_response,
            report_title=title,
            persona=persona,
        )
        tracer.log_finance_agent(question, round_num, is_final=is_done)
        
        result.conversation.append(ConversationTurn(
            speaker=f"{persona} (Finance Agent)",
            message=question,
        ))
        
        if is_done:
            result.final_summary = question
            tracer.log_system("Analysis Complete", "Finance Agent has concluded the analysis")
            break
        
        # Data Analyst answers - with SQL query tracking
        tracer.start_step()
        
        # Create callback to capture SQL queries
        def on_tool_call(sql: str, result: str, tool_id: str, row_count: int):
            tracer.log_tool_call("query_data", sql, round_num)
            tracer.log_tool_result(result, row_count, round_num)
        
        answer, analyst_history = run_data_analyst_agent(
            question=question,
            paths=paths,
            conversation_history=analyst_history,
            report_context=report_context,
            tool_call_callback=on_tool_call,
        )
        tracer.log_data_analyst(answer, round_num)
        
        result.conversation.append(ConversationTurn(
            speaker="Data Analyst",
            message=answer,
        ))
        
        analyst_response = answer
    
    if not result.final_summary and result.rounds >= max_rounds:
        result.final_summary = f"(Analysis stopped after {max_rounds} rounds without conclusion)"
        tracer.log_system("Max Rounds Reached", result.final_summary)
    
    # Complete trace
    trace = tracer.complete(result.final_summary, result.rounds)
    
    # Save trace
    if save_trace:
        trace_path = tracer.save_trace()
        tracer.log_system("Trace Saved", f"Trace saved to {trace_path}")
    
    return result, trace


if __name__ == "__main__":
    result, trace = run_traced_analysis(
        report_id="mrr_growth",
        report_title="Net MRR Growth",
        persona="CFO",
        max_rounds=3,
        verbose=True,
        save_trace=True,
    )
    
    print("\n" + "=" * 60)
    print("TRACE SUMMARY")
    print("=" * 60)
    print(f"Trace ID: {trace.trace_id}")
    print(f"Total Steps: {len(trace.steps)}")
    print(f"Total Rounds: {trace.total_rounds}")
    print(f"Started: {trace.started_at}")
    print(f"Completed: {trace.completed_at}")
