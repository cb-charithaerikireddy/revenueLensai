#!/usr/bin/env python3
"""
Run multi-agent report analysis.

The Finance Agent (CEO/CFO/Finance Analyst) views a report and asks questions.
The Data Analyst Agent queries the data and provides insights.
The conversation continues until the Finance Agent summarizes their understanding.

Usage:
    python run_analysis.py --report-id mrr_growth
    python run_analysis.py --report-id mrr_growth --persona CEO --max-rounds 5
    python run_analysis.py --list  # List available reports
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from report_registry import list_available_reports, get_report_paths
from orchestrator import run_multi_agent_analysis, print_analysis_result


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run multi-agent report analysis (Finance Agent + Data Analyst Agent)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_analysis.py --report-id mrr_growth
  python run_analysis.py --report-id mrr_growth --persona CEO --max-rounds 5
  python run_analysis.py --list

Data folder structure:
  data/report_data/{report_id}_report_data.csv
  data/report_query/{report_id}_query.sql
  data/vud_data/{report_id}_vud_data.csv
  data/base_data/subscriptions.csv, customers.csv, ...
""",
    )
    parser.add_argument("--report-id", help="Report identifier (e.g. mrr_growth)")
    parser.add_argument("--title", help="Report title for display (default: derived from report_id)")
    parser.add_argument("--persona", default="CFO", choices=["CFO", "CEO", "Finance Analyst"],
                        help="Finance persona (default: CFO)")
    parser.add_argument("--max-rounds", type=int, default=5, help="Max Q&A rounds (default: 5)")
    parser.add_argument("--quiet", action="store_true", help="Don't print conversation as it happens")
    parser.add_argument("--list", action="store_true", help="List available reports and exit")
    args = parser.parse_args()

    if args.list:
        reports = list_available_reports()
        if not reports:
            print("No reports found. Add {report_id}_report_data.csv files to data/report_data/")
            return 1
        print("Available reports:")
        for r in reports:
            paths = get_report_paths(r)
            status = []
            if paths.report_data_csv:
                status.append("report_data")
            if paths.report_query_sql:
                status.append("query")
            if paths.report_meta_json:
                status.append("meta")
            print(f"  - {r} ({', '.join(status)})")
        return 0

    if not args.report_id:
        parser.print_help()
        print("\nError: --report-id is required (or use --list to see available reports)")
        return 1

    paths = get_report_paths(args.report_id)
    if not paths.exists():
        print(f"Error: Report '{args.report_id}' not found.")
        print(f"Expected: data/report_data/{args.report_id}_report_data.csv")
        print("\nUse --list to see available reports.")
        return 1

    result = run_multi_agent_analysis(
        report_id=args.report_id,
        report_title=args.title,
        persona=args.persona,
        max_rounds=args.max_rounds,
        verbose=not args.quiet,
    )

    if args.quiet:
        print_analysis_result(result)

    return 0


if __name__ == "__main__":
    sys.exit(main())
