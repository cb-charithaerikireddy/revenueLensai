"""
Query engine for report and base table CSVs using DuckDB.
Only SELECT queries are allowed (read-only).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import duckdb


class CSVQueryEngine:
    """Loads CSVs into DuckDB and executes read-only SQL."""

    def __init__(self) -> None:
        self._conn = duckdb.connect(":memory:")
        self._table_names: list[str] = []

    def load_report_csv(self, path: str | Path) -> str:
        """Load report data CSV as table 'report_data'. Returns table name."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Report CSV not found: {path}")
        self._conn.execute(
            "CREATE OR REPLACE TABLE report_data AS SELECT * FROM read_csv_auto(?)",
            [str(path.absolute())],
        )
        self._table_names.append("report_data")
        return "report_data"

    def load_base_table_csv(self, table_name: str, path: str | Path) -> str:
        """Load a base table CSV. Table name must be valid (alphanumeric + underscore)."""
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", table_name):
            raise ValueError(f"Invalid table name: {table_name}")
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Base table CSV not found: {path}")
        self._conn.execute(
            f'CREATE OR REPLACE TABLE "{table_name}" AS SELECT * FROM read_csv_auto(?)',
            [str(path.absolute())],
        )
        self._table_names.append(table_name)
        return table_name

    def load_base_tables(self, name_to_path: dict[str, str]) -> list[str]:
        """Load multiple base tables. Keys = table names, values = CSV paths."""
        loaded = []
        for name, path in name_to_path.items():
            self.load_base_table_csv(name, path)
            loaded.append(name)
        return loaded

    def get_table_names(self) -> list[str]:
        return list(self._table_names)

    def get_schema_hint(self) -> str:
        """Return a short schema summary for the agent (table names + column names)."""
        # Key columns to highlight for common analysis patterns
        key_columns = {
            "subscription_histories": [
                "handle", "current_plan_handle", "initial_plan_handle", "mrr", "cmrr",
                "status", "cmrr_sub_status", "current_term_start", "current_term_end",
                "cancelled_at", "cancel_reason", "customer_id", "currency_code"
            ],
            "subscriptions": [
                "id", "handle", "plan_id", "state", "customer_id", "quantity",
                "created_at", "activated_at", "cancelled_at", "cancel_reason",
                "currency", "name", "plan_amount", "actual_plan_amount"
            ],
            "customers": [
                "id", "handle", "first_name", "last_name", "email", "company",
                "country", "segment", "geo", "business_type", "business_vertical",
                "customer_type", "acquisition_channel", "created_at"
            ],
        }
        
        lines = []
        for t in self._table_names:
            try:
                self._conn.execute(f'SELECT * FROM "{t}" LIMIT 0')
                col_names = [d[0] for d in self._conn.description]
                
                # For known tables, highlight key columns
                if t in key_columns:
                    key_cols = [c for c in key_columns[t] if c in col_names]
                    other_count = len(col_names) - len(key_cols)
                    lines.append(f"- {t} ({len(col_names)} columns):")
                    lines.append(f"    KEY COLUMNS: {key_cols}")
                    if other_count > 0:
                        lines.append(f"    (+ {other_count} more columns)")
                elif len(col_names) <= 15:
                    lines.append(f"- {t}: columns = {col_names}")
                else:
                    # For tables with many columns, show first 10 + count
                    lines.append(f"- {t}: {col_names[:10]} ... (+{len(col_names)-10} more)")
            except Exception:
                lines.append(f"- {t}: (schema not available)")
        return "\n".join(lines)

    @staticmethod
    def _is_read_only(sql: str) -> bool:
        """Allow only SELECT (and WITH for CTEs). Reject INSERT/UPDATE/DELETE/DDL."""
        # Normalize: strip, uppercase, and collapse whitespace
        normalized = " ".join(sql.strip().upper().split())
        # Allow empty or comment-only
        if not normalized or normalized.startswith("--"):
            return False
        # Must start with SELECT or WITH
        if normalized.startswith("SELECT ") or normalized.startswith("WITH "):
            forbidden = (
                "INSERT ",
                "UPDATE ",
                "DELETE ",
                "DROP ",
                "CREATE ",
                "ALTER ",
                "TRUNCATE ",
                "GRANT ",
                "REVOKE ",
            )
            return not any(normalized.find(k) != -1 for k in forbidden)
        return False

    def execute(self, sql: str) -> str:
        """
        Execute a read-only SQL query. Returns result as JSON string.
        Only SELECT (and WITH ... SELECT) is allowed.
        """
        if not self._is_read_only(sql):
            return json.dumps(
                {"error": "Only SELECT queries are allowed. Request rejected."}
            )
        try:
            result = self._conn.execute(sql).fetchall()
            columns = [d[0] for d in self._conn.description]
            rows = [list(r) for r in result]
            # Convert non-JSON-serializable types
            for row in rows:
                for i, v in enumerate(row):
                    if hasattr(v, "isoformat"):
                        row[i] = v.isoformat()
                    elif hasattr(v, "__float__") and isinstance(
                        v, (int, float)
                    ) is False:
                        try:
                            row[i] = float(v)
                        except (TypeError, ValueError):
                            row[i] = str(v)
            out = {"columns": columns, "rows": rows, "row_count": len(rows)}
            return json.dumps(out, default=str)
        except Exception as e:
            return json.dumps({"error": str(e)})

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> CSVQueryEngine:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
