#!/usr/bin/env python3
"""
Run analysis with web UI visualization.
This script runs the multi-agent analysis and opens a web UI to visualize the flow.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from report_registry import list_available_reports
from orchestrator_with_trace import run_traced_analysis
from web_ui import run_server


def main():
    parser = argparse.ArgumentParser(
        description="Run multi-agent report analysis with web visualization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_with_ui.py --report-id mrr_growth
  python run_with_ui.py --report-id mrr_growth --persona CEO --max-rounds 4
  python run_with_ui.py --ui-only  # Just start the UI to view existing traces
        """
    )
    parser.add_argument(
        "--report-id", "-r",
        help="Report identifier (e.g., mrr_growth)"
    )
    parser.add_argument(
        "--persona", "-p",
        default="CFO",
        choices=["CFO", "CEO", "Finance Analyst"],
        help="Finance persona (default: CFO)"
    )
    parser.add_argument(
        "--max-rounds", "-m",
        type=int,
        default=3,
        help="Maximum conversation rounds (default: 3)"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Web UI port (default: 8080)"
    )
    parser.add_argument(
        "--ui-only",
        action="store_true",
        help="Only start the web UI, don't run analysis"
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Don't auto-open browser"
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List available reports"
    )
    
    args = parser.parse_args()
    
    if args.list:
        reports = list_available_reports()
        if not reports:
            print("No reports found in data/report_data/")
            return
        print("\nAvailable reports:")
        for r in reports:
            print(f"  - {r}")
        return
    
    if not args.ui_only and not args.report_id:
        parser.error("--report-id is required unless using --ui-only")
    
    # Run analysis first if requested
    if not args.ui_only:
        print("\n" + "=" * 60)
        print("RUNNING MULTI-AGENT ANALYSIS")
        print("=" * 60)
        print(f"Report: {args.report_id}")
        print(f"Persona: {args.persona}")
        print(f"Max Rounds: {args.max_rounds}")
        print("=" * 60 + "\n")
        
        result, trace = run_traced_analysis(
            report_id=args.report_id,
            persona=args.persona,
            max_rounds=args.max_rounds,
            verbose=True,
            save_trace=True,
        )
        
        print("\n" + "=" * 60)
        print("ANALYSIS COMPLETE")
        print("=" * 60)
        print(f"Trace ID: {trace.trace_id}")
        print(f"Total Steps: {len(trace.steps)}")
        print(f"Total Rounds: {trace.total_rounds}")
        print("=" * 60 + "\n")
    
    # Open browser
    if not args.no_browser:
        def open_browser():
            time.sleep(1)
            webbrowser.open(f"http://localhost:{args.port}")
        threading.Thread(target=open_browser, daemon=True).start()
    
    # Start web UI
    print(f"\n🌐 Starting web UI at http://localhost:{args.port}")
    print("   Press Ctrl+C to stop\n")
    run_server(args.port)


if __name__ == "__main__":
    main()
