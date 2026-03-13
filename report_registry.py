"""
Report registry: maps report_id to data file paths using convention-based folder structure.

Folder structure:
  data/
    report_data/{report_id}_report_data.csv
    report_query/{report_id}_query.sql
    vud_data/{report_id}_vud_data.csv
    base_data/subscriptions.csv, customers.csv, subscription_histories.csv, ...
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

_DATA_DIR = Path(__file__).resolve().parent / "data"


@dataclass
class ReportPaths:
    """Paths to all data files for a report."""
    report_id: str
    report_data_csv: Path | None
    report_query_sql: Path | None
    report_meta_json: Path | None
    base_data_dir: Path

    def exists(self) -> bool:
        """Check if at least report data exists."""
        return self.report_data_csv is not None and self.report_data_csv.exists()

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "report_data_csv": str(self.report_data_csv) if self.report_data_csv else None,
            "report_query_sql": str(self.report_query_sql) if self.report_query_sql else None,
            "report_meta_json": str(self.report_meta_json) if self.report_meta_json else None,
            "base_data_dir": str(self.base_data_dir),
        }


def get_report_paths(report_id: str, data_dir: Path | None = None) -> ReportPaths:
    """
    Get paths to all data files for a report by convention.

    Args:
        report_id: Report identifier (e.g. "mrr_growth", "net_mrr")
        data_dir: Optional override for data directory (default: ./data/)

    Returns:
        ReportPaths with paths to report_data, report_query, report_meta, and base_data dir
    """
    data_dir = Path(data_dir) if data_dir else _DATA_DIR

    report_data_csv = data_dir / "report_data" / f"{report_id}_report_data.csv"
    report_query_sql = data_dir / "report_query" / f"{report_id}_query.sql"
    report_meta_json = data_dir / "report_meta" / f"{report_id}_meta.json"
    base_data_dir = data_dir / "base_data"

    return ReportPaths(
        report_id=report_id,
        report_data_csv=report_data_csv if report_data_csv.exists() else None,
        report_query_sql=report_query_sql if report_query_sql.exists() else None,
        report_meta_json=report_meta_json if report_meta_json.exists() else None,
        base_data_dir=base_data_dir,
    )


def list_available_reports(data_dir: Path | None = None) -> list[str]:
    """List all report IDs that have report_data CSVs."""
    data_dir = Path(data_dir) if data_dir else _DATA_DIR
    report_data_dir = data_dir / "report_data"
    if not report_data_dir.exists():
        return []
    report_ids = []
    for f in report_data_dir.glob("*_report_data.csv"):
        report_id = f.stem.replace("_report_data", "")
        report_ids.append(report_id)
    return sorted(report_ids)


def get_base_table_paths(data_dir: Path | None = None) -> dict[str, Path]:
    """Get all base table CSVs as {table_name: path}."""
    data_dir = Path(data_dir) if data_dir else _DATA_DIR
    base_data_dir = data_dir / "base_data"
    if not base_data_dir.exists():
        return {}
    tables = {}
    for f in base_data_dir.glob("*.csv"):
        table_name = f.stem  # e.g. subscriptions.csv -> subscriptions
        tables[table_name] = f
    return tables


def load_report_data_as_text(paths: ReportPaths, max_rows: int = 50) -> str:
    """Load report data CSV and return as formatted text for the agent."""
    if not paths.report_data_csv or not paths.report_data_csv.exists():
        return "(No report data available)"
    import csv
    with open(paths.report_data_csv, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        return "(Empty report data)"
    header = rows[0]
    data_rows = rows[1 : max_rows + 1]
    lines = [" | ".join(header)]
    lines.append("-" * len(lines[0]))
    for row in data_rows:
        lines.append(" | ".join(str(c)[:30] for c in row))
    if len(rows) > max_rows + 1:
        lines.append(f"... and {len(rows) - max_rows - 1} more rows")
    return "\n".join(lines)


def load_report_sql(paths: ReportPaths) -> str | None:
    """Load report SQL query as text."""
    if not paths.report_query_sql or not paths.report_query_sql.exists():
        return None
    return paths.report_query_sql.read_text(encoding="utf-8").strip()


def load_report_meta(paths: ReportPaths) -> dict[str, Any] | None:
    """Load report metadata from JSON file."""
    if not paths.report_meta_json or not paths.report_meta_json.exists():
        return None
    import json
    with open(paths.report_meta_json, encoding="utf-8") as f:
        return json.load(f)


def format_report_meta_for_prompt(meta: dict[str, Any] | None) -> str:
    """Format report metadata as text for agent prompts."""
    if not meta:
        return ""
    
    lines = []
    lines.append(f"Report: {meta.get('title', 'Unknown')}")
    
    if meta.get('description'):
        lines.append(f"Description: {meta['description']}")
    
    if meta.get('type'):
        lines.append(f"Type: {meta['type']} ({meta.get('period', '')})")
    
    if meta.get('metrics'):
        lines.append("\nMetrics:")
        for m in meta['metrics']:
            lines.append(f"  - {m['name']}: {m.get('description', '')}")
    
    if meta.get('business_context'):
        lines.append(f"\nBusiness Context: {meta['business_context']}")
    
    if meta.get('typical_questions'):
        lines.append("\nTypical questions users ask:")
        for q in meta['typical_questions'][:5]:
            lines.append(f"  - {q}")
    
    return "\n".join(lines)
