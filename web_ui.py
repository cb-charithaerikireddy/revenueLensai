"""
Simple Web UI for visualizing the multi-agent analysis flow.
Uses Python's built-in http.server for a lightweight solution.
"""
from __future__ import annotations

import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Multi-Agent Report Analysis</title>
    <style>
        :root {
            --bg-primary: #1a1a2e;
            --bg-secondary: #16213e;
            --bg-card: #0f3460;
            --text-primary: #eaeaea;
            --text-secondary: #a0a0a0;
            --accent-blue: #4da8da;
            --accent-green: #4ecca3;
            --accent-orange: #ff6b35;
            --accent-purple: #9b59b6;
            --border-color: #2a2a4a;
        }
        
        * { box-sizing: border-box; margin: 0; padding: 0; }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container { max-width: 1400px; margin: 0 auto; }
        
        h1 {
            text-align: center;
            margin-bottom: 30px;
            color: var(--accent-blue);
            font-size: 2rem;
        }
        
        .header-info {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 30px;
        }
        
        .info-card {
            background: var(--bg-secondary);
            padding: 15px 20px;
            border-radius: 10px;
            border-left: 4px solid var(--accent-blue);
        }
        
        .info-card label {
            display: block;
            font-size: 0.8rem;
            color: var(--text-secondary);
            margin-bottom: 5px;
        }
        
        .info-card .value {
            font-size: 1.1rem;
            font-weight: 600;
        }
        
        .flow-container {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        
        .flow-step {
            background: var(--bg-secondary);
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid var(--border-color);
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .flow-step:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.3);
        }
        
        .step-header {
            padding: 15px 20px;
            display: flex;
            align-items: center;
            gap: 15px;
            cursor: pointer;
        }
        
        .step-icon {
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.2rem;
        }
        
        .step-system .step-icon { background: var(--bg-card); }
        .step-finance_agent .step-icon { background: var(--accent-blue); }
        .step-data_analyst .step-icon { background: var(--accent-green); }
        .step-tool_call .step-icon { background: var(--accent-orange); }
        .step-tool_result .step-icon { background: var(--accent-purple); }
        .step-error .step-icon { background: #e74c3c; }
        
        .step-info { flex: 1; }
        
        .step-title {
            font-weight: 600;
            margin-bottom: 3px;
        }
        
        .step-meta {
            font-size: 0.85rem;
            color: var(--text-secondary);
        }
        
        .step-duration {
            background: var(--bg-card);
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.85rem;
            color: var(--accent-green);
        }
        
        .step-content {
            padding: 0 20px 20px 75px;
            display: none;
        }
        
        .step-content.expanded { display: block; }
        
        .step-content pre {
            background: var(--bg-primary);
            padding: 15px;
            border-radius: 8px;
            overflow-x: auto;
            font-size: 0.9rem;
            line-height: 1.5;
            white-space: pre-wrap;
            word-wrap: break-word;
        }
        
        .step-tool_call .step-content pre {
            background: #1e3a5f;
            border-left: 4px solid var(--accent-orange);
        }
        
        .step-tool_result .step-content pre {
            background: #1e3a5f;
            border-left: 4px solid var(--accent-purple);
        }
        
        .sql-keyword { color: #ff79c6; font-weight: bold; }
        .sql-string { color: #f1fa8c; }
        .sql-number { color: #bd93f9; }
        
        .result-table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
            font-size: 0.85rem;
        }
        
        .result-table th {
            background: var(--accent-purple);
            color: white;
            padding: 8px 12px;
            text-align: left;
        }
        
        .result-table td {
            padding: 8px 12px;
            border-bottom: 1px solid var(--border-color);
        }
        
        .result-table tr:nth-child(even) {
            background: rgba(255,255,255,0.05);
        }
        
        .row-count {
            display: inline-block;
            background: var(--accent-purple);
            color: white;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.8rem;
            margin-left: 10px;
        }
        
        .expand-btn {
            background: none;
            border: none;
            color: var(--text-secondary);
            cursor: pointer;
            font-size: 1.2rem;
            transition: transform 0.3s;
        }
        
        .expand-btn.rotated { transform: rotate(180deg); }
        
        .summary-section {
            margin-top: 30px;
            background: linear-gradient(135deg, var(--bg-card), var(--bg-secondary));
            padding: 25px;
            border-radius: 12px;
            border: 2px solid var(--accent-green);
        }
        
        .summary-section h2 {
            color: var(--accent-green);
            margin-bottom: 15px;
        }
        
        .summary-content {
            white-space: pre-wrap;
            line-height: 1.7;
        }
        
        .no-trace {
            text-align: center;
            padding: 60px;
            color: var(--text-secondary);
        }
        
        .trace-list {
            margin-bottom: 30px;
        }
        
        .trace-item {
            background: var(--bg-secondary);
            padding: 15px 20px;
            border-radius: 8px;
            margin-bottom: 10px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: background 0.2s;
        }
        
        .trace-item:hover { background: var(--bg-card); }
        
        .trace-item.active {
            border: 2px solid var(--accent-blue);
        }
        
        @media (max-width: 768px) {
            .step-content { padding-left: 20px; }
            .header-info { grid-template-columns: 1fr; }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔍 Multi-Agent Report Analysis</h1>
        
        <div id="trace-selector" class="trace-list"></div>
        
        <div id="trace-view">
            <div class="no-trace">
                <p>No trace loaded. Run an analysis first:</p>
                <pre style="text-align:left;display:inline-block;margin-top:20px;padding:20px;background:var(--bg-secondary);border-radius:8px;">python orchestrator_with_trace.py</pre>
            </div>
        </div>
    </div>
    
    <script>
        let currentTrace = null;
        
        function formatTimestamp(ts) {
            return new Date(ts).toLocaleString();
        }
        
        function getIcon(stepType) {
            const icons = {
                'system': '⚙️',
                'finance_agent': '👔',
                'data_analyst': '📊',
                'tool_call': '🔧',
                'tool_result': '📋',
                'error': '❌'
            };
            return icons[stepType] || '•';
        }
        
        function toggleStep(stepId) {
            const content = document.getElementById(`content-${stepId}`);
            const btn = document.getElementById(`btn-${stepId}`);
            content.classList.toggle('expanded');
            btn.classList.toggle('rotated');
        }
        
        function renderTrace(trace) {
            currentTrace = trace;
            const view = document.getElementById('trace-view');
            
            let html = `
                <div class="header-info">
                    <div class="info-card">
                        <label>Report</label>
                        <div class="value">${trace.report_title}</div>
                    </div>
                    <div class="info-card">
                        <label>Persona</label>
                        <div class="value">${trace.persona}</div>
                    </div>
                    <div class="info-card">
                        <label>Total Rounds</label>
                        <div class="value">${trace.total_rounds}</div>
                    </div>
                    <div class="info-card">
                        <label>Total Steps</label>
                        <div class="value">${trace.steps.length}</div>
                    </div>
                </div>
                
                <div class="flow-container">
            `;
            
            for (const step of trace.steps) {
                const rowCount = step.metadata?.row_count;
                const rowCountBadge = rowCount !== undefined ? 
                    `<span class="row-count">${rowCount} rows</span>` : '';
                    
                html += `
                    <div class="flow-step step-${step.step_type}">
                        <div class="step-header" onclick="toggleStep(${step.step_id})">
                            <div class="step-icon">${getIcon(step.step_type)}</div>
                            <div class="step-info">
                                <div class="step-title">${step.title}${rowCountBadge}</div>
                                <div class="step-meta">${formatTimestamp(step.timestamp)}</div>
                            </div>
                            ${step.duration_ms ? `<div class="step-duration">${step.duration_ms}ms</div>` : ''}
                            <button class="expand-btn" id="btn-${step.step_id}">▼</button>
                        </div>
                        <div class="step-content" id="content-${step.step_id}">
                            ${renderStepContent(step)}
                        </div>
                    </div>
                `;
            }
            
            html += '</div>';
            
            if (trace.final_summary) {
                html += `
                    <div class="summary-section">
                        <h2>📝 Final Summary</h2>
                        <div class="summary-content">${escapeHtml(trace.final_summary)}</div>
                    </div>
                `;
            }
            
            view.innerHTML = html;
        }
        
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        
        function highlightSQL(sql) {
            const keywords = ['SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'JOIN', 
                            'LEFT', 'RIGHT', 'INNER', 'ON', 'AND', 'OR', 'AS', 'SUM', 
                            'COUNT', 'AVG', 'MAX', 'MIN', 'CASE', 'WHEN', 'THEN', 'ELSE', 
                            'END', 'LIMIT', 'OFFSET', 'DESC', 'ASC', 'DISTINCT', 'IN',
                            'DATE_TRUNC', 'COALESCE', 'NULL', 'NOT', 'LIKE', 'BETWEEN'];
            let highlighted = escapeHtml(sql);
            keywords.forEach(kw => {
                const regex = new RegExp('\\\\b' + kw + '\\\\b', 'gi');
                highlighted = highlighted.replace(regex, `<span class="sql-keyword">${kw}</span>`);
            });
            return highlighted;
        }
        
        function renderToolResult(content) {
            try {
                const data = JSON.parse(content);
                if (data.error) {
                    return `<pre style="color:#e74c3c;">Error: ${escapeHtml(data.error)}</pre>`;
                }
                if (data.columns && data.rows) {
                    let html = `<div style="color:var(--accent-green);margin-bottom:10px;">
                        Returned <strong>${data.row_count}</strong> rows
                    </div>`;
                    html += '<table class="result-table"><thead><tr>';
                    data.columns.forEach(col => {
                        html += `<th>${escapeHtml(col)}</th>`;
                    });
                    html += '</tr></thead><tbody>';
                    const maxRows = Math.min(data.rows.length, 10);
                    for (let i = 0; i < maxRows; i++) {
                        html += '<tr>';
                        data.rows[i].forEach(val => {
                            html += `<td>${escapeHtml(String(val ?? ''))}</td>`;
                        });
                        html += '</tr>';
                    }
                    html += '</tbody></table>';
                    if (data.rows.length > 10) {
                        html += `<div style="color:var(--text-secondary);margin-top:10px;font-size:0.85rem;">
                            ... and ${data.rows.length - 10} more rows
                        </div>`;
                    }
                    return html;
                }
            } catch (e) {}
            return `<pre>${escapeHtml(content)}</pre>`;
        }
        
        function renderStepContent(step) {
            if (step.step_type === 'tool_call') {
                return `<pre>${highlightSQL(step.content)}</pre>`;
            } else if (step.step_type === 'tool_result') {
                return renderToolResult(step.content);
            }
            return `<pre>${escapeHtml(step.content)}</pre>`;
        }
        
        function loadTraces() {
            fetch('/api/traces')
                .then(r => r.json())
                .then(traces => {
                    const selector = document.getElementById('trace-selector');
                    if (traces.length === 0) {
                        selector.innerHTML = '';
                        return;
                    }
                    
                    let html = '<h3 style="margin-bottom:15px;color:var(--text-secondary)">Recent Traces</h3>';
                    for (const t of traces) {
                        html += `
                            <div class="trace-item" onclick="loadTrace('${t.id}')">
                                <div>
                                    <strong>${t.report_title}</strong>
                                    <div style="font-size:0.85rem;color:var(--text-secondary)">${t.started_at}</div>
                                </div>
                                <div style="color:var(--accent-green)">${t.rounds} rounds</div>
                            </div>
                        `;
                    }
                    selector.innerHTML = html;
                    
                    // Auto-load the most recent trace
                    if (traces.length > 0) {
                        loadTrace(traces[0].id);
                    }
                });
        }
        
        function loadTrace(traceId) {
            fetch(`/api/trace/${traceId}`)
                .then(r => r.json())
                .then(trace => renderTrace(trace));
        }
        
        // Load traces on page load
        loadTraces();
    </script>
</body>
</html>
"""


class AnalysisUIHandler(SimpleHTTPRequestHandler):
    """Custom handler for the analysis UI."""
    
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path == "/" or path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode())
            return
        
        if path == "/api/traces":
            self.send_json(self.list_traces())
            return
        
        if path.startswith("/api/trace/"):
            trace_id = path.split("/")[-1]
            trace = self.load_trace(trace_id)
            if trace:
                self.send_json(trace)
            else:
                self.send_error(404, "Trace not found")
            return
        
        super().do_GET()
    
    def send_json(self, data: Any):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())
    
    def list_traces(self) -> list[dict]:
        traces_dir = Path(_SCRIPT_DIR) / "traces"
        if not traces_dir.exists():
            return []
        
        traces = []
        for f in sorted(traces_dir.glob("*.json"), reverse=True)[:10]:
            try:
                data = json.loads(f.read_text())
                traces.append({
                    "id": f.stem,
                    "report_title": data.get("report_title", "Unknown"),
                    "started_at": data.get("started_at", ""),
                    "rounds": data.get("total_rounds", 0),
                })
            except Exception:
                pass
        return traces
    
    def load_trace(self, trace_id: str) -> dict | None:
        trace_path = Path(_SCRIPT_DIR) / "traces" / f"{trace_id}.json"
        if trace_path.exists():
            return json.loads(trace_path.read_text())
        return None
    
    def log_message(self, format, *args):
        print(f"[WebUI] {args[0]}")


def run_server(port: int = 8080):
    """Run the web UI server."""
    server = HTTPServer(("", port), AnalysisUIHandler)
    print(f"\n🌐 Web UI running at http://localhost:{port}")
    print("   Press Ctrl+C to stop\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run the analysis visualization web UI")
    parser.add_argument("--port", type=int, default=8080, help="Port to run on (default: 8080)")
    args = parser.parse_args()
    run_server(args.port)
