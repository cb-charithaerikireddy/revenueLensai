"""
Enhanced Analysis UI with multi-agent conversation view:
- Report data visualization
- CEO/Finance Agent asking business questions
- Data Analyst Agent answering with data queries
- Query logs showing all SQL executed
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from report_registry import get_report_paths, load_report_data_as_text, load_report_sql, load_report_meta
from credentials import load_credentials


@dataclass
class AnalysisSession:
    """Tracks an analysis session with all conversations and queries."""
    session_id: str
    started_at: str = ""
    status: str = "idle"
    report_id: str = ""
    report_title: str = ""
    report_data: list[dict] = field(default_factory=list)
    persona: str = "CEO"
    current_round: int = 0
    max_rounds: int = 4
    final_summary: str = ""
    agent_conversations: list[dict] = field(default_factory=list)
    query_logs: list[dict] = field(default_factory=list)
    thinking_logs: list[dict] = field(default_factory=list)  # Data Analyst's thinking process
    error_message: str = ""
    
    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "status": self.status,
            "report_id": self.report_id,
            "report_title": self.report_title,
            "report_data": self.report_data,
            "persona": self.persona,
            "current_round": self.current_round,
            "max_rounds": self.max_rounds,
            "final_summary": self.final_summary,
            "agent_conversations": self.agent_conversations,
            "query_logs": self.query_logs,
            "thinking_logs": self.thinking_logs,
            "error_message": self.error_message,
        }


_current_session: AnalysisSession | None = None
_session_lock = threading.Lock()


def get_current_session() -> AnalysisSession | None:
    with _session_lock:
        return _current_session


def create_session(report_id: str, persona: str = "CEO") -> AnalysisSession:
    global _current_session
    with _session_lock:
        session = AnalysisSession(
            session_id=f"{report_id}_{int(time.time())}",
            started_at=datetime.now().isoformat(),
            report_id=report_id,
            persona=persona,
            status="idle"
        )
        _current_session = session
        return session


def run_multi_agent_analysis_async(session: AnalysisSession):
    """Run the multi-agent analysis in a background thread."""
    from finance_agent import run_finance_agent
    from data_analyst_agent import run_data_analyst_agent
    
    try:
        session.status = "running"
        session.started_at = datetime.now().isoformat()
        
        paths = get_report_paths(session.report_id)
        if not paths.exists():
            session.status = "error"
            session.error_message = f"Report data not found for: {session.report_id}"
            return
        
        # Load report data for display
        if paths.report_data_csv and paths.report_data_csv.exists():
            import csv
            with open(paths.report_data_csv, 'r') as f:
                reader = csv.DictReader(f)
                session.report_data = list(reader)
        
        # Load report metadata
        report_meta = load_report_meta(paths)
        if report_meta:
            session.report_title = report_meta.get("name", session.report_id)
        else:
            session.report_title = session.report_id.replace("_", " ").title()
        
        # Build report context for Data Analyst
        report_context = f"Report: {session.report_title}"
        report_sql = load_report_sql(paths)
        if report_sql:
            report_context += f"\n\nReport SQL:\n{report_sql[:2000]}..."
        
        # Track queries via callback
        def on_tool_call(sql: str, result: str, tool_id: str, row_count: int):
            session.query_logs.append({
                "timestamp": datetime.now().isoformat(),
                "round": session.current_round,
                "sql": sql,
                "result_preview": result[:1000] if len(result) > 1000 else result,
                "row_count": row_count,
                "tool_id": tool_id,
            })
        
        # Track thinking/reasoning via callback
        def on_thinking(thinking_text: str):
            session.thinking_logs.append({
                "timestamp": datetime.now().isoformat(),
                "round": session.current_round,
                "thinking": thinking_text,
            })
        
        finance_history: list[dict[str, Any]] = []
        analyst_history: list[dict[str, Any]] = []
        analyst_response: str | None = None
        
        for round_num in range(1, session.max_rounds + 1):
            session.current_round = round_num
            
            # Finance Agent asks a question
            question, finance_history, is_done = run_finance_agent(
                paths=paths,
                conversation_history=finance_history,
                analyst_response=analyst_response,
                report_title=session.report_title,
                persona=session.persona,
            )
            
            session.agent_conversations.append({
                "timestamp": datetime.now().isoformat(),
                "round": round_num,
                "agent": "finance",
                "agent_name": f"{session.persona}",
                "message": question,
                "is_summary": is_done,
            })
            
            if is_done:
                session.final_summary = question
                session.status = "completed"
                return
            
            # Data Analyst answers with data
            answer, analyst_history = run_data_analyst_agent(
                question=question,
                paths=paths,
                conversation_history=analyst_history,
                report_context=report_context,
                tool_call_callback=on_tool_call,
                thinking_callback=on_thinking,
            )
            
            session.agent_conversations.append({
                "timestamp": datetime.now().isoformat(),
                "round": round_num,
                "agent": "analyst",
                "agent_name": "Data Analyst",
                "message": answer,
                "queries_this_round": len([q for q in session.query_logs if q.get("round") == round_num]),
            })
            
            analyst_response = answer
        
        # Max rounds reached - Generate comprehensive summary
        session.current_round = session.max_rounds + 1
        
        # Collect all analyst answers for summary
        analyst_answers = [
            msg["message"] for msg in session.agent_conversations 
            if msg.get("agent") == "analyst"
        ]
        all_insights = "\n\n---\n\n".join(analyst_answers)
        
        # Ask Finance Agent to provide final summary
        summary_request = f"""Based on all the Data Analyst's findings below, provide your FINAL SUMMARY.

DATA ANALYST'S FINDINGS:
{all_insights}

Now provide your comprehensive SUMMARY with:
1. Key Findings (3-5 bullet points of the most important insights)
2. Key Numbers (the most important metrics discovered)
3. Recommended Actions (2-3 specific actions based on the data)

Start with **SUMMARY:**"""
        
        finance_history.append({"role": "user", "content": summary_request})
        
        from credentials import get_bedrock_client
        try:
            client = get_bedrock_client()
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 2048,
                "messages": finance_history,
            }
            response = client.invoke_model(
                modelId="anthropic.claude-3-haiku-20240307-v1:0",
                contentType="application/json",
                accept="application/json",
                body=json.dumps(body),
            )
            response_body = json.loads(response["body"].read())
            summary_text = ""
            for block in response_body.get("content", []):
                if block.get("type") == "text":
                    summary_text = block.get("text", "").strip()
                    break
            
            session.final_summary = summary_text if summary_text else f"Analysis completed after {session.max_rounds} rounds."
        except Exception as e:
            # Fallback: Create summary from analyst answers
            session.final_summary = f"**SUMMARY:**\n\nAnalysis completed after {session.max_rounds} rounds.\n\n**Key Findings from Data Analyst:**\n\n{all_insights[:2000]}"
        
        session.agent_conversations.append({
            "timestamp": datetime.now().isoformat(),
            "round": session.max_rounds,
            "agent": "finance",
            "agent_name": f"{session.persona}",
            "message": session.final_summary,
            "is_summary": True,
        })
        
        session.status = "completed"
        
    except Exception as e:
        session.status = "error"
        session.error_message = str(e)
        import traceback
        traceback.print_exc()


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-Agent Report Analysis</title>
    <style>
        :root {
            --bg-primary: #0f172a;
            --bg-secondary: #1e293b;
            --bg-card: #334155;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --accent-blue: #3b82f6;
            --accent-green: #22c55e;
            --accent-orange: #f97316;
            --accent-purple: #a855f7;
            --accent-red: #ef4444;
            --accent-cyan: #06b6d4;
            --border-color: #475569;
            --finance-color: #f59e0b;
            --analyst-color: #10b981;
        }
        
        * { box-sizing: border-box; margin: 0; padding: 0; }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
        }
        
        .header {
            background: linear-gradient(135deg, var(--bg-secondary), #1a365d);
            padding: 20px 30px;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .header h1 {
            font-size: 1.5rem;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        
        .header-right {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        
        .round-indicator {
            background: var(--bg-card);
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.9rem;
        }
        
        .round-indicator span { color: var(--accent-cyan); font-weight: 600; }
        
        .status-badge {
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 500;
        }
        
        .status-idle { background: var(--bg-card); color: var(--text-secondary); }
        .status-running { background: var(--accent-blue); color: white; animation: pulse 1.5s infinite; }
        .status-completed { background: var(--accent-green); color: white; }
        .status-error { background: var(--accent-red); color: white; }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }
        
        .tabs {
            display: flex;
            background: var(--bg-secondary);
            border-bottom: 1px solid var(--border-color);
            padding: 0 20px;
        }
        
        .tab {
            padding: 15px 25px;
            cursor: pointer;
            border-bottom: 3px solid transparent;
            color: var(--text-secondary);
            font-weight: 500;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .tab:hover { color: var(--text-primary); background: rgba(255,255,255,0.05); }
        .tab.active { color: var(--accent-blue); border-bottom-color: var(--accent-blue); }
        
        .tab-badge {
            background: var(--accent-purple);
            color: white;
            padding: 2px 8px;
            border-radius: 10px;
            font-size: 0.75rem;
        }
        
        .container { padding: 30px; max-width: 1600px; margin: 0 auto; }
        
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        
        /* Report Tab */
        .report-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 25px;
            gap: 30px;
        }
        
        .report-info { flex: 1; }
        
        .report-title {
            font-size: 2rem;
            color: var(--accent-blue);
            margin-bottom: 10px;
        }
        
        .report-meta {
            color: var(--text-secondary);
            font-size: 0.95rem;
        }
        
        .analyze-section {
            background: var(--bg-secondary);
            padding: 25px;
            border-radius: 12px;
            min-width: 350px;
        }
        
        .analyze-section h3 {
            margin-bottom: 15px;
            color: var(--text-secondary);
            font-size: 0.85rem;
            text-transform: uppercase;
        }
        
        .persona-select {
            width: 100%;
            padding: 12px;
            background: var(--bg-primary);
            border: 2px solid var(--border-color);
            border-radius: 8px;
            color: var(--text-primary);
            font-size: 1rem;
            margin-bottom: 15px;
            cursor: pointer;
        }
        
        .persona-select:focus { border-color: var(--accent-blue); outline: none; }
        
        .analyze-btn {
            width: 100%;
            background: linear-gradient(135deg, var(--finance-color), var(--accent-orange));
            color: white;
            border: none;
            padding: 16px 30px;
            border-radius: 10px;
            font-size: 1.1rem;
            font-weight: 600;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .analyze-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(245, 158, 11, 0.4);
        }
        
        .analyze-btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }
        
        .analyze-btn .spinner {
            width: 20px;
            height: 20px;
            border: 3px solid rgba(255,255,255,0.3);
            border-top-color: white;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
        }
        
        @keyframes spin { to { transform: rotate(360deg); } }
        
        .data-table {
            width: 100%;
            border-collapse: collapse;
            background: var(--bg-secondary);
            border-radius: 12px;
            overflow: hidden;
            font-size: 0.9rem;
        }
        
        .data-table th {
            background: var(--bg-card);
            padding: 14px 12px;
            text-align: left;
            font-weight: 600;
            color: var(--text-secondary);
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        
        .data-table td {
            padding: 12px;
            border-bottom: 1px solid var(--border-color);
        }
        
        .data-table tr:hover { background: rgba(255,255,255,0.03); }
        .data-table .number { text-align: right; font-family: 'Monaco', monospace; }
        .data-table .positive { color: var(--accent-green); }
        .data-table .negative { color: var(--accent-red); }
        
        /* Conversation Tab - Side by Side */
        .conversation-container {
            display: flex;
            flex-direction: column;
            gap: 30px;
        }
        
        .conversation-round {
            background: var(--bg-secondary);
            border-radius: 16px;
            overflow: hidden;
        }
        
        .round-header {
            background: var(--bg-card);
            padding: 12px 20px;
            display: flex;
            align-items: center;
            gap: 10px;
            font-weight: 600;
        }
        
        .round-number {
            background: var(--accent-purple);
            color: white;
            width: 28px;
            height: 28px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.85rem;
        }
        
        .conversation-pair {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0;
        }
        
        .agent-message {
            padding: 25px;
            border-right: 1px solid var(--border-color);
        }
        
        .agent-message:last-child { border-right: none; }
        
        .agent-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 15px;
        }
        
        .agent-avatar {
            width: 50px;
            height: 50px;
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
        }
        
        .agent-finance .agent-avatar { background: linear-gradient(135deg, var(--finance-color), var(--accent-orange)); }
        .agent-analyst .agent-avatar { background: linear-gradient(135deg, var(--analyst-color), var(--accent-cyan)); }
        
        .agent-info h4 { font-size: 1rem; margin-bottom: 3px; }
        .agent-info .agent-role { font-size: 0.8rem; color: var(--text-secondary); }
        
        .agent-finance .agent-info h4 { color: var(--finance-color); }
        .agent-analyst .agent-info h4 { color: var(--analyst-color); }
        
        .message-content {
            line-height: 1.7;
            white-space: pre-wrap;
            font-size: 0.95rem;
        }
        
        .query-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: var(--bg-card);
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 0.8rem;
            margin-top: 15px;
            color: var(--accent-orange);
        }
        
        .thinking-box {
            background: linear-gradient(135deg, #1a2744, #1e3a5f);
            border: 1px solid var(--accent-cyan);
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 15px;
            font-size: 0.9rem;
        }
        
        .thinking-header {
            color: var(--accent-cyan);
            font-weight: 600;
            font-size: 0.8rem;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 6px;
        }
        
        .thinking-content {
            color: var(--text-secondary);
            line-height: 1.6;
            white-space: pre-wrap;
            font-style: italic;
        }
        
        /* Summary Card */
        .summary-card {
            background: linear-gradient(135deg, var(--bg-card), var(--bg-secondary));
            border: 2px solid var(--accent-green);
            border-radius: 16px;
            padding: 30px;
            margin-top: 30px;
        }
        
        .summary-card h3 {
            color: var(--accent-green);
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 1.3rem;
        }
        
        .summary-content {
            line-height: 1.8;
            white-space: pre-wrap;
        }
        
        /* Query Logs Tab */
        .query-log {
            background: var(--bg-secondary);
            border-radius: 12px;
            margin-bottom: 20px;
            overflow: hidden;
        }
        
        .query-header {
            padding: 15px 20px;
            background: var(--bg-card);
            display: flex;
            justify-content: space-between;
            align-items: center;
            cursor: pointer;
        }
        
        .query-header:hover { background: #3d4f66; }
        
        .query-info {
            display: flex;
            align-items: center;
            gap: 15px;
            flex: 1;
        }
        
        .query-number {
            background: var(--accent-orange);
            color: white;
            width: 32px;
            height: 32px;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
            flex-shrink: 0;
        }
        
        .query-details { flex: 1; }
        .query-title { font-weight: 600; margin-bottom: 4px; }
        .query-preview {
            color: var(--accent-cyan);
            font-family: 'Monaco', 'Menlo', monospace;
            font-size: 0.8rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            max-width: 600px;
            margin-top: 4px;
        }
        .query-meta { color: var(--text-secondary); font-size: 0.85rem; }
        
        .expand-icon {
            color: var(--text-secondary);
            transition: transform 0.2s;
            margin-left: 15px;
        }
        .query-log.expanded .expand-icon { transform: rotate(180deg); }
        
        .row-badge {
            background: var(--accent-purple);
            color: white;
            padding: 5px 14px;
            border-radius: 15px;
            font-size: 0.85rem;
        }
        
        .query-body {
            display: none;
            padding: 20px;
            border-top: 1px solid var(--border-color);
            animation: slideDown 0.3s ease-out;
        }
        
        .query-body.expanded { display: block; }
        
        @keyframes slideDown {
            from { opacity: 0; transform: translateY(-10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .query-log {
            transition: box-shadow 0.2s;
        }
        
        .query-log.expanded {
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }
        
        .sql-code {
            background: var(--bg-primary);
            padding: 20px;
            border-radius: 8px;
            font-family: 'Monaco', 'Menlo', monospace;
            font-size: 0.85rem;
            line-height: 1.6;
            overflow-x: auto;
            white-space: pre-wrap;
            border-left: 4px solid var(--accent-orange);
        }
        
        .sql-keyword { color: #ff79c6; font-weight: 600; }
        .sql-function { color: #8be9fd; }
        
        .query-result {
            margin-top: 15px;
            padding: 15px;
            background: var(--bg-primary);
            border-radius: 8px;
            border-left: 4px solid var(--accent-green);
            max-height: 300px;
            overflow: auto;
        }
        
        .empty-state {
            text-align: center;
            padding: 80px 40px;
            color: var(--text-secondary);
        }
        
        .empty-state .icon { font-size: 5rem; margin-bottom: 25px; opacity: 0.4; }
        .empty-state h3 { margin-bottom: 10px; font-size: 1.3rem; }
        
        /* Loading animation */
        .loading-dots {
            display: inline-flex;
            gap: 4px;
        }
        
        .loading-dots span {
            width: 8px;
            height: 8px;
            background: var(--accent-blue);
            border-radius: 50%;
            animation: bounce 1.4s infinite;
        }
        
        .loading-dots span:nth-child(2) { animation-delay: 0.2s; }
        .loading-dots span:nth-child(3) { animation-delay: 0.4s; }
        
        @keyframes bounce {
            0%, 80%, 100% { transform: scale(0); }
            40% { transform: scale(1); }
        }
        
        /* Report Summary Card */
        .report-summary-card {
            background: linear-gradient(135deg, #1a365d, #2d3748);
            border: 2px solid var(--accent-green);
            border-radius: 16px;
            padding: 25px;
            margin-bottom: 25px;
            animation: fadeIn 0.5s ease-out;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(-10px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .summary-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 1px solid var(--border-color);
        }
        
        .summary-header h3 {
            color: var(--accent-green);
            font-size: 1.3rem;
            margin: 0;
        }
        
        .summary-meta {
            color: var(--text-secondary);
            font-size: 0.85rem;
        }
        
        .summary-body {
            line-height: 1.8;
            color: var(--text-primary);
            font-size: 0.95rem;
        }
        
        .summary-body strong, .summary-body b {
            color: var(--accent-cyan);
        }
        
        .summary-body ul, .summary-body ol {
            margin: 10px 0 10px 20px;
        }
        
        .summary-body li {
            margin: 8px 0;
        }
        
        .summary-actions {
            display: flex;
            gap: 15px;
            margin-top: 20px;
            padding-top: 20px;
            border-top: 1px solid var(--border-color);
        }
        
        .view-details-btn {
            background: var(--accent-green);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 8px;
            font-size: 0.9rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .view-details-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 15px rgba(34, 197, 94, 0.3);
        }
        
        .view-details-btn.secondary {
            background: var(--bg-card);
            color: var(--text-primary);
        }
        
        .view-details-btn.secondary:hover {
            background: var(--accent-orange);
            box-shadow: 0 4px 15px rgba(249, 115, 22, 0.3);
        }
        
        @media (max-width: 1024px) {
            .conversation-pair { grid-template-columns: 1fr; }
            .agent-message { border-right: none; border-bottom: 1px solid var(--border-color); }
            .report-header { flex-direction: column; }
            .analyze-section { min-width: auto; width: 100%; }
            .summary-actions { flex-direction: column; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 Multi-Agent Report Analysis</h1>
        <div class="header-right">
            <div class="round-indicator">Round: <span id="current-round">0</span> / <span id="max-rounds">4</span></div>
            <div id="status-badge" class="status-badge status-idle">Ready</div>
        </div>
    </div>
    
    <div class="tabs">
        <div class="tab active" data-tab="report">📊 Report Data</div>
        <div class="tab" data-tab="conversation">
            💬 Agent Conversation
            <span id="conv-badge" class="tab-badge" style="display:none">0</span>
        </div>
        <div class="tab" data-tab="queries">
            🔧 Query Logs
            <span id="query-badge" class="tab-badge" style="display:none">0</span>
        </div>
    </div>
    
    <div class="container">
        <!-- Report Tab -->
        <div id="tab-report" class="tab-content active">
            <div class="report-header">
                <div class="report-info">
                    <h2 id="report-title" class="report-title">Net MRR Growth Report</h2>
                    <p class="report-meta">Monthly Recurring Revenue analysis showing growth components</p>
                </div>
                <div class="analyze-section">
                    <h3>Start Analysis</h3>
                    <select id="persona-select" class="persona-select">
                        <option value="CEO">👔 CEO - Strategic Focus</option>
                        <option value="CFO">💰 CFO - Financial Focus</option>
                        <option value="VP Sales">📈 VP Sales - Revenue Focus</option>
                    </select>
                    <button id="analyze-btn" class="analyze-btn" onclick="runAnalysis()">
                        🚀 Analyze with AI Agents
                    </button>
                </div>
            </div>
            
            <!-- Analysis Summary (shown after completion) -->
            <div id="report-summary" class="report-summary-card" style="display:none;">
                <div class="summary-header">
                    <h3>✨ AI Analysis Summary</h3>
                    <span class="summary-meta" id="summary-meta"></span>
                </div>
                <div class="summary-body" id="summary-body"></div>
                <div class="summary-actions">
                    <button class="view-details-btn" onclick="document.querySelector('[data-tab=conversation]').click()">
                        💬 View Full Conversation
                    </button>
                    <button class="view-details-btn secondary" onclick="document.querySelector('[data-tab=queries]').click()">
                        🔧 View Query Logs
                    </button>
                </div>
            </div>
            
            <div id="report-table-container">
                <table class="data-table" id="report-table">
                    <thead><tr><th>Loading...</th></tr></thead>
                    <tbody></tbody>
                </table>
            </div>
        </div>
        
        <!-- Conversation Tab -->
        <div id="tab-conversation" class="tab-content">
            <div id="conversation-content" class="conversation-container">
                <div class="empty-state">
                    <div class="icon">💬</div>
                    <h3>No Conversation Yet</h3>
                    <p>Click "Analyze with AI Agents" to start the multi-agent analysis</p>
                </div>
            </div>
        </div>
        
        <!-- Query Logs Tab -->
        <div id="tab-queries" class="tab-content">
            <div id="queries-content">
                <div class="empty-state">
                    <div class="icon">🔧</div>
                    <h3>No Queries Yet</h3>
                    <p>SQL queries executed by the Data Analyst will appear here</p>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let pollInterval = null;
        
        document.querySelectorAll('.tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
                tab.classList.add('active');
                document.getElementById('tab-' + tab.dataset.tab).classList.add('active');
            });
        });
        
        function formatNumber(val) {
            const num = parseFloat(val);
            if (isNaN(num)) return val;
            return num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        }
        
        function highlightSQL(sql) {
            const keywords = ['SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'JOIN', 
                            'LEFT', 'RIGHT', 'INNER', 'ON', 'AND', 'OR', 'AS', 
                            'LIMIT', 'DESC', 'ASC', 'DISTINCT', 'IN', 'NOT', 'NULL',
                            'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'BETWEEN', 'LIKE', 'HAVING'];
            const functions = ['SUM', 'COUNT', 'AVG', 'MAX', 'MIN', 'ROUND', 'DATE_TRUNC', 'COALESCE', 'ABS'];
            
            let result = sql.replace(/</g, '&lt;').replace(/>/g, '&gt;');
            
            keywords.forEach(kw => {
                const regex = new RegExp('\\\\b' + kw + '\\\\b', 'gi');
                result = result.replace(regex, `<span class="sql-keyword">${kw}</span>`);
            });
            
            functions.forEach(fn => {
                const regex = new RegExp('\\\\b' + fn + '\\\\b', 'gi');
                result = result.replace(regex, `<span class="sql-function">${fn}</span>`);
            });
            
            return result;
        }
        
        function loadReportData() {
            const table = document.getElementById('report-table');
            table.innerHTML = '<thead><tr><th>Loading report data...</th></tr></thead>';
            
            fetch('/api/report-data')
                .then(r => {
                    if (!r.ok) throw new Error('API error: ' + r.status);
                    return r.json();
                })
                .then(data => {
                    console.log('Report data loaded:', data.rows?.length, 'rows');
                    if (data.title) {
                        document.getElementById('report-title').textContent = data.title;
                    }
                    if (data.rows && data.rows.length > 0) {
                        renderReportTable(data.columns, data.rows);
                    } else {
                        table.innerHTML = '<thead><tr><th>No data available</th></tr></thead>';
                    }
                })
                .catch(err => {
                    console.error('Failed to load report data:', err);
                    table.innerHTML = '<thead><tr><th style="color:red">Error loading data: ' + err.message + '</th></tr></thead>';
                });
        }
        
        function renderReportTable(columns, rows) {
            const table = document.getElementById('report-table');
            let html = '<thead><tr>';
            columns.forEach(col => { html += `<th>${col.replace(/_/g, ' ')}</th>`; });
            html += '</tr></thead><tbody>';
            
            rows.forEach(row => {
                html += '<tr>';
                columns.forEach(col => {
                    const val = row[col];
                    const numVal = parseFloat(val);
                    let cls = '';
                    let displayVal = val || '-';
                    
                    if (!isNaN(numVal) && !col.includes('YEAR') && !col.includes('DATE')) {
                        cls = 'number';
                        if (numVal > 0 && (col.includes('GROWTH') || col.includes('NEW'))) cls += ' positive';
                        if (numVal < 0) cls += ' negative';
                        displayVal = formatNumber(val);
                    }
                    
                    html += `<td class="${cls}">${displayVal}</td>`;
                });
                html += '</tr>';
            });
            html += '</tbody>';
            table.innerHTML = html;
        }
        
        function runAnalysis() {
            const persona = document.getElementById('persona-select').value;
            const btn = document.getElementById('analyze-btn');
            
            btn.disabled = true;
            btn.innerHTML = '<div class="spinner"></div> Analyzing...';
            
            // Hide previous summary
            const summaryCard = document.getElementById('report-summary');
            if (summaryCard) summaryCard.style.display = 'none';
            
            // Reset badges
            document.getElementById('conv-badge').style.display = 'none';
            document.getElementById('query-badge').style.display = 'none';
            
            // Switch to conversation tab
            document.querySelector('[data-tab="conversation"]').click();
            
            fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ persona: persona })
            })
            .then(r => r.json())
            .then(data => {
                startPolling();
            });
        }
        
        function startPolling() {
            if (pollInterval) clearInterval(pollInterval);
            pollInterval = setInterval(checkStatus, 1500);
            checkStatus();
        }
        
        function checkStatus() {
            fetch('/api/status')
                .then(r => r.json())
                .then(data => {
                    updateUI(data);
                    
                    if (data.status === 'completed' || data.status === 'error') {
                        clearInterval(pollInterval);
                        const btn = document.getElementById('analyze-btn');
                        btn.disabled = false;
                        btn.innerHTML = '🚀 Analyze with AI Agents';
                        
                        // Switch to Report tab to show summary
                        if (data.status === 'completed') {
                            setTimeout(() => {
                                document.querySelector('[data-tab="report"]').click();
                            }, 500);
                        }
                    }
                });
        }
        
        function updateUI(data) {
            updateStatus(data.status);
            document.getElementById('current-round').textContent = data.current_round || 0;
            document.getElementById('max-rounds').textContent = data.max_rounds || 4;
            
            if (data.conversation_count > 0) {
                document.getElementById('conv-badge').style.display = 'inline';
                document.getElementById('conv-badge').textContent = data.conversation_count;
            }
            if (data.query_count > 0) {
                document.getElementById('query-badge').style.display = 'inline';
                document.getElementById('query-badge').textContent = data.query_count;
            }
            
            // Load full session data
            loadSessionData();
        }
        
        function updateStatus(status) {
            const badge = document.getElementById('status-badge');
            badge.className = 'status-badge status-' + status;
            const labels = {
                'idle': 'Ready',
                'running': 'Agents Working...',
                'completed': 'Completed',
                'error': 'Error'
            };
            badge.textContent = labels[status] || status;
        }
        
        function loadSessionData() {
            fetch('/api/session')
                .then(r => r.json())
                .then(session => {
                    if (session.agent_conversations) {
                        renderConversation(session);
                    }
                    if (session.query_logs) {
                        renderQueryLogs(session);
                    }
                    // Show summary on Report tab when completed
                    if (session.status === 'completed' && session.final_summary) {
                        showReportSummary(session);
                    }
                });
        }
        
        function showReportSummary(session) {
            const summaryCard = document.getElementById('report-summary');
            const summaryBody = document.getElementById('summary-body');
            const summaryMeta = document.getElementById('summary-meta');
            
            if (!summaryCard || !session.final_summary) return;
            
            // Format the summary text
            let summaryHtml = formatSummaryText(session.final_summary);
            
            summaryBody.innerHTML = summaryHtml;
            summaryMeta.textContent = `${session.persona} Analysis • ${session.max_rounds} rounds • ${session.query_logs?.length || 0} queries`;
            summaryCard.style.display = 'block';
        }
        
        function formatSummaryText(text) {
            if (!text) return '';
            
            // Convert markdown-like formatting to HTML
            let html = text
                // Escape HTML
                .replace(/</g, '&lt;').replace(/>/g, '&gt;')
                // Bold **text** or __text__
                .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
                .replace(/__([^_]+)__/g, '<strong>$1</strong>')
                // Headers
                .replace(/^### (.+)$/gm, '<h4 style="color:var(--accent-cyan);margin:15px 0 10px 0;">$1</h4>')
                .replace(/^## (.+)$/gm, '<h3 style="color:var(--accent-green);margin:20px 0 10px 0;">$1</h3>')
                // Bullet points
                .replace(/^[•\-\*] (.+)$/gm, '<li>$1</li>')
                // Numbered lists
                .replace(/^\d+\. (.+)$/gm, '<li>$1</li>')
                // Line breaks
                .replace(/\n\n/g, '</p><p style="margin:10px 0;">')
                .replace(/\n/g, '<br>');
            
            // Wrap consecutive <li> in <ul>
            html = html.replace(/(<li>.*?<\/li>)+/gs, match => `<ul style="margin:10px 0 10px 20px;">${match}</ul>`);
            
            return `<p style="margin:10px 0;">${html}</p>`;
        }
        
        function renderConversation(session) {
            const container = document.getElementById('conversation-content');
            if (!session.agent_conversations || session.agent_conversations.length === 0) {
                return;
            }
            
            // Group by rounds
            const rounds = {};
            session.agent_conversations.forEach(msg => {
                const r = msg.round || 1;
                if (!rounds[r]) rounds[r] = [];
                rounds[r].push(msg);
            });
            
            // Group thinking by rounds
            const thinkingByRound = {};
            if (session.thinking_logs) {
                session.thinking_logs.forEach(t => {
                    const r = t.round || 1;
                    if (!thinkingByRound[r]) thinkingByRound[r] = [];
                    thinkingByRound[r].push(t.thinking);
                });
            }
            
            let html = '';
            
            Object.keys(rounds).sort((a,b) => a-b).forEach(roundNum => {
                const msgs = rounds[roundNum];
                const financeMsg = msgs.find(m => m.agent === 'finance');
                const analystMsg = msgs.find(m => m.agent === 'analyst');
                const roundThinking = thinkingByRound[roundNum] || [];
                
                html += `
                    <div class="conversation-round">
                        <div class="round-header">
                            <div class="round-number">${roundNum}</div>
                            <span>Round ${roundNum}</span>
                        </div>
                        <div class="conversation-pair">
                `;
                
                // Finance Agent (left side)
                if (financeMsg) {
                    html += `
                        <div class="agent-message agent-finance">
                            <div class="agent-header">
                                <div class="agent-avatar">👔</div>
                                <div class="agent-info">
                                    <h4>${financeMsg.agent_name || 'CEO'}</h4>
                                    <div class="agent-role">Finance Agent - Asking Questions</div>
                                </div>
                            </div>
                            <div class="message-content">${escapeHtml(financeMsg.message)}</div>
                        </div>
                    `;
                }
                
                // Data Analyst (right side) with thinking
                if (analystMsg || roundThinking.length > 0) {
                    html += `
                        <div class="agent-message agent-analyst">
                            <div class="agent-header">
                                <div class="agent-avatar">📊</div>
                                <div class="agent-info">
                                    <h4>Data Analyst</h4>
                                    <div class="agent-role">Analyzing Data & Running Queries</div>
                                </div>
                            </div>
                    `;
                    
                    // Show thinking process
                    if (roundThinking.length > 0) {
                        roundThinking.forEach((thought, idx) => {
                            html += `
                                <div class="thinking-box">
                                    <div class="thinking-header">💭 Thinking (Step ${idx + 1})</div>
                                    <div class="thinking-content">${escapeHtml(thought)}</div>
                                </div>
                            `;
                        });
                    }
                    
                    if (analystMsg) {
                        html += `
                            <div class="message-content">${escapeHtml(analystMsg.message)}</div>
                            ${analystMsg.queries_this_round ? `<div class="query-badge">🔧 ${analystMsg.queries_this_round} queries executed</div>` : ''}
                        `;
                    }
                    
                    html += '</div>';
                } else if (session.status === 'running') {
                    html += `
                        <div class="agent-message agent-analyst">
                            <div class="agent-header">
                                <div class="agent-avatar">📊</div>
                                <div class="agent-info">
                                    <h4>Data Analyst</h4>
                                    <div class="agent-role">Analyzing Data & Running Queries</div>
                                </div>
                            </div>
                            <div class="message-content" style="color: var(--text-secondary)">
                                <div class="loading-dots"><span></span><span></span><span></span></div>
                                Analyzing...
                            </div>
                        </div>
                    `;
                }
                
                html += '</div></div>';
            });
            
            // Add summary if available
            if (session.final_summary && session.status === 'completed') {
                html += `
                    <div class="summary-card">
                        <h3>✨ Final Summary</h3>
                        <div class="summary-content">${escapeHtml(session.final_summary)}</div>
                    </div>
                `;
            }
            
            container.innerHTML = html;
        }
        
        function escapeHtml(text) {
            if (!text) return '';
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML.replace(/\\n/g, '<br>');
        }
        
        function renderQueryLogs(session) {
            const container = document.getElementById('queries-content');
            if (!session.query_logs || session.query_logs.length === 0) {
                return;
            }
            
            let html = '<div class="query-list-header" style="margin-bottom:20px;padding:15px;background:var(--bg-secondary);border-radius:10px;">' +
                       '<strong>📊 Click any query to see full SQL and results</strong>' +
                       '<span style="float:right;color:var(--text-secondary)">' + session.query_logs.length + ' queries total</span></div>';
            
            session.query_logs.forEach((query, idx) => {
                const time = new Date(query.timestamp).toLocaleTimeString();
                const sqlPreview = getSQLPreview(query.sql);
                const queryDesc = getQueryDescription(query.sql);
                
                html += `
                    <div class="query-log" id="query-log-${idx}">
                        <div class="query-header" onclick="toggleQuery(${idx})">
                            <div class="query-info">
                                <div class="query-number">${idx + 1}</div>
                                <div class="query-details">
                                    <div class="query-title">${queryDesc} <span style="color:var(--accent-purple);font-weight:normal;font-size:0.85rem">(Round ${query.round})</span></div>
                                    <div class="query-preview">${sqlPreview}</div>
                                    <div class="query-meta">⏱️ ${time} • 📄 ${query.row_count} rows returned</div>
                                </div>
                            </div>
                            <span class="row-badge">${query.row_count} rows</span>
                            <span class="expand-icon">▼</span>
                        </div>
                        <div class="query-body" id="query-body-${idx}">
                            <h4 style="margin-bottom:15px;color:var(--accent-orange)">📝 Full SQL Query</h4>
                            <div class="sql-code">${highlightSQL(query.sql)}</div>
                            <h4 style="margin:20px 0 15px 0;color:var(--accent-green)">📊 Query Results</h4>
                            <div class="query-result">
                                <pre style="font-size:0.8rem;overflow:auto;white-space:pre-wrap;">${query.result_preview}</pre>
                            </div>
                        </div>
                    </div>
                `;
            });
            container.innerHTML = html;
        }
        
        function getSQLPreview(sql) {
            // Get first meaningful line of SQL
            const cleaned = sql.replace(/\\s+/g, ' ').trim();
            const preview = cleaned.length > 80 ? cleaned.substring(0, 80) + '...' : cleaned;
            return preview;
        }
        
        function getQueryDescription(sql) {
            const sqlUpper = sql.toUpperCase();
            
            // Detect table being queried
            const fromMatch = sql.match(/FROM\\s+([\\w_]+)/i);
            const table = fromMatch ? fromMatch[1] : 'data';
            
            // Detect aggregation
            if (sqlUpper.includes('SUM(') || sqlUpper.includes('COUNT(') || sqlUpper.includes('AVG(')) {
                if (sqlUpper.includes('GROUP BY')) {
                    const groupMatch = sql.match(/GROUP BY\\s+([\\w_,\\s]+)/i);
                    const groupCol = groupMatch ? groupMatch[1].split(',')[0].trim() : '';
                    if (sqlUpper.includes('SUM(')) return `Aggregating sums from ${table} by ${groupCol || 'group'}`;
                    if (sqlUpper.includes('COUNT(')) return `Counting records from ${table} by ${groupCol || 'group'}`;
                    return `Aggregating ${table} by ${groupCol || 'group'}`;
                }
                return `Calculating totals from ${table}`;
            }
            
            // Detect distinct
            if (sqlUpper.includes('DISTINCT')) {
                return `Finding unique values from ${table}`;
            }
            
            // Detect ordering/top N
            if (sqlUpper.includes('ORDER BY') && sqlUpper.includes('LIMIT')) {
                const descMatch = sqlUpper.includes('DESC');
                return descMatch ? `Finding top items from ${table}` : `Finding bottom items from ${table}`;
            }
            
            // Detect filtering
            if (sqlUpper.includes('WHERE')) {
                return `Filtering records from ${table}`;
            }
            
            // Default
            return `Querying ${table}`;
        }
        
        function toggleQuery(idx) {
            const log = document.getElementById('query-log-' + idx);
            const body = document.getElementById('query-body-' + idx);
            log.classList.toggle('expanded');
            body.classList.toggle('expanded');
        }
        
        // Initialize
        loadReportData();
    </script>
</body>
</html>
"""


class AnalysisUIHandler(SimpleHTTPRequestHandler):
    """HTTP handler for the analysis UI."""
    
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path == "/" or path == "/index.html":
            self.send_html(HTML_TEMPLATE)
            return
        
        if path == "/api/report-data":
            self.send_json(self.get_report_data())
            return
        
        if path == "/api/status":
            session = get_current_session()
            if session:
                self.send_json({
                    "status": session.status,
                    "current_round": session.current_round,
                    "max_rounds": session.max_rounds,
                    "conversation_count": len(session.agent_conversations),
                    "query_count": len(session.query_logs),
                })
            else:
                self.send_json({"status": "idle", "current_round": 0, "max_rounds": 4, "conversation_count": 0, "query_count": 0})
            return
        
        if path == "/api/session":
            session = get_current_session()
            if session:
                self.send_json(session.to_dict())
            else:
                self.send_json({})
            return
        
        super().do_GET()
    
    def do_POST(self):
        if self.path == "/api/analyze":
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = json.loads(body) if body else {}
            persona = data.get("persona", "CEO")
            
            session = create_session("mrr_growth", persona)
            thread = threading.Thread(target=run_multi_agent_analysis_async, args=(session,))
            thread.start()
            
            self.send_json({"status": "started", "session_id": session.session_id})
            return
        
        self.send_error(404)
    
    def send_html(self, content: str):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(content.encode())
    
    def send_json(self, data: Any):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode())
    
    def get_report_data(self) -> dict:
        paths = get_report_paths("mrr_growth")
        result = {"title": "Net MRR Growth", "columns": [], "rows": []}
        
        report_meta = load_report_meta(paths)
        if report_meta:
            result["title"] = report_meta.get("name", "Report")
        
        if paths.report_data_csv and paths.report_data_csv.exists():
            import csv
            with open(paths.report_data_csv, 'r') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                if rows:
                    result["columns"] = list(rows[0].keys())
                    result["rows"] = rows
        
        return result
    
    def log_message(self, format, *args):
        print(f"[UI] {args[0]}")


def run_server(port: int = 8080):
    """Run the analysis UI server."""
    load_credentials()
    server = HTTPServer(("127.0.0.1", port), AnalysisUIHandler)
    print(f"\n{'='*50}")
    print(f"🤖 Multi-Agent Analysis Dashboard")
    print(f"   http://127.0.0.1:{port}")
    print(f"{'='*50}")
    print(f"\nPress Ctrl+C to stop\n")
    sys.stdout.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run the analysis dashboard")
    parser.add_argument("--port", type=int, default=8080, help="Port (default: 8080)")
    args = parser.parse_args()
    run_server(args.port)
