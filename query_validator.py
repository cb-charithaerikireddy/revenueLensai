"""
Query Validator: Validates SQL queries against the loaded schema.
Runs as a pre-flight check before executing queries.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from schema_loader import get_schema_loader, SchemaLoader


@dataclass
class ValidationResult:
    """Result of query validation."""
    is_valid: bool
    query: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    tables_used: list[str] = field(default_factory=list)
    columns_used: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "tables_used": self.tables_used,
            "columns_used": self.columns_used,
            "suggestions": self.suggestions,
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


class QueryValidator:
    """Validates SQL queries against schema definitions."""
    
    def __init__(self, schema_loader: SchemaLoader | None = None):
        self.loader = schema_loader or get_schema_loader()
        self._known_tables = set(self.loader.get_all_table_names())
        # Build column lookup
        self._table_columns: dict[str, set[str]] = {}
        for table in self._known_tables:
            cols = self.loader.get_table_columns(table)
            self._table_columns[table] = {c['name'].lower() for c in cols}
    
    def validate(self, sql: str) -> ValidationResult:
        """Validate a SQL query against the schema."""
        result = ValidationResult(is_valid=True, query=sql)
        
        # Normalize SQL for parsing
        sql_upper = sql.upper()
        sql_normalized = " ".join(sql.split())
        
        # Check 1: Only SELECT allowed
        if not self._is_select_query(sql_normalized):
            result.is_valid = False
            result.errors.append("Only SELECT queries are allowed (no INSERT/UPDATE/DELETE/DDL)")
            return result
        
        # Check 2: Extract and validate tables
        tables_in_query = self._extract_tables(sql_normalized)
        result.tables_used = tables_in_query
        
        for table in tables_in_query:
            table_lower = table.lower()
            if table_lower not in self._known_tables and table_lower != 'report_data':
                result.is_valid = False
                result.errors.append(f"Unknown table: '{table}'. Available tables: {list(self._known_tables)}")
        
        # Check 3: Extract and validate columns (best effort)
        columns_in_query = self._extract_columns(sql_normalized)
        result.columns_used = columns_in_query
        
        # Try to validate columns against known tables
        for table in tables_in_query:
            table_lower = table.lower()
            if table_lower in self._table_columns:
                valid_cols = self._table_columns[table_lower]
                for col in columns_in_query:
                    col_lower = col.lower()
                    # Skip * and aggregate functions
                    if col_lower in ('*', 'count', 'sum', 'avg', 'min', 'max'):
                        continue
                    # Check if column exists (approximate - may have false positives)
                    if '.' in col_lower:
                        # table.column format
                        tbl, c = col_lower.split('.', 1)
                        if tbl in self._table_columns and c not in self._table_columns[tbl]:
                            result.warnings.append(f"Column '{c}' may not exist in table '{tbl}'")
        
        # Check 4: Common SQL issues
        self._check_common_issues(sql_normalized, result)
        
        # Check 5: Add schema-aware suggestions
        self._add_suggestions(sql_normalized, result)
        
        return result
    
    def _is_select_query(self, sql: str) -> bool:
        """Check if query is a SELECT (read-only) query."""
        sql_upper = sql.strip().upper()
        if not (sql_upper.startswith("SELECT") or sql_upper.startswith("WITH")):
            return False
        
        forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "TRUNCATE"]
        return not any(f" {kw} " in f" {sql_upper} " for kw in forbidden)
    
    def _extract_tables(self, sql: str) -> list[str]:
        """Extract table names from SQL (best effort)."""
        tables = []
        sql_upper = sql.upper()
        
        # Match FROM table and JOIN table patterns
        from_pattern = r'\bFROM\s+["\']?(\w+)["\']?'
        join_pattern = r'\bJOIN\s+["\']?(\w+)["\']?'
        
        tables.extend(re.findall(from_pattern, sql, re.IGNORECASE))
        tables.extend(re.findall(join_pattern, sql, re.IGNORECASE))
        
        return list(set(tables))
    
    def _extract_columns(self, sql: str) -> list[str]:
        """Extract column names from SQL (best effort)."""
        columns = []
        
        # Extract from SELECT clause
        select_match = re.search(r'SELECT\s+(.*?)\s+FROM', sql, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_clause = select_match.group(1)
            # Split by comma, handle functions
            for part in select_clause.split(','):
                part = part.strip()
                # Remove aliases
                part = re.sub(r'\s+AS\s+\w+', '', part, flags=re.IGNORECASE)
                # Extract column name from expressions
                col_match = re.search(r'(\w+(?:\.\w+)?)', part)
                if col_match:
                    columns.append(col_match.group(1))
        
        # Extract from WHERE clause
        where_match = re.search(r'WHERE\s+(.+?)(?:GROUP|ORDER|LIMIT|$)', sql, re.IGNORECASE | re.DOTALL)
        if where_match:
            where_clause = where_match.group(1)
            col_matches = re.findall(r'(\w+(?:\.\w+)?)\s*[=<>!]', where_clause)
            columns.extend(col_matches)
        
        # Extract from GROUP BY
        group_match = re.search(r'GROUP\s+BY\s+(.+?)(?:HAVING|ORDER|LIMIT|$)', sql, re.IGNORECASE)
        if group_match:
            group_clause = group_match.group(1)
            columns.extend(re.findall(r'(\w+(?:\.\w+)?)', group_clause))
        
        # Extract from ORDER BY
        order_match = re.search(r'ORDER\s+BY\s+(.+?)(?:LIMIT|$)', sql, re.IGNORECASE)
        if order_match:
            order_clause = order_match.group(1)
            columns.extend(re.findall(r'(\w+(?:\.\w+)?)', order_clause))
        
        return list(set(columns))
    
    def _check_common_issues(self, sql: str, result: ValidationResult) -> None:
        """Check for common SQL issues and add warnings."""
        sql_upper = sql.upper()
        
        # Check for SELECT * (generally discouraged for large tables)
        if "SELECT *" in sql_upper and any(t in ['subscription_histories', 'subscriptions', 'customers'] 
                                           for t in result.tables_used):
            result.warnings.append("SELECT * on large tables may return many columns. Consider specifying columns.")
        
        # Check for missing LIMIT on large tables
        if "LIMIT" not in sql_upper and any(t in ['subscription_histories', 'customers'] 
                                            for t in result.tables_used):
            result.warnings.append("Consider adding LIMIT clause for large tables to avoid returning too many rows.")
        
        # Check for proper quoting of column names with spaces
        if re.search(r'["\'].*\s.*["\']', sql) is None and "MONTH_AND_YEAR" not in sql:
            # Look for potential unquoted column names with underscores that might have spaces in source
            pass
        
        # Note: is_cmrr column exists in normalized schema but not in denormalized CSV exports
        # So we don't warn about it for CSV-based queries
    
    def _add_suggestions(self, sql: str, result: ValidationResult) -> None:
        """Add helpful suggestions based on the query."""
        sql_lower = sql.lower()
        
        # If querying subscription_histories without customer info
        if 'subscription_histories' in sql_lower and 'customer' not in sql_lower:
            if 'segment' in sql_lower or 'country' in sql_lower:
                result.suggestions.append(
                    "To get customer segment/country, JOIN with subscriptions then customers: "
                    "subscription_histories sh JOIN subscriptions s ON sh.subscription_id = s.id "
                    "JOIN customers c ON s.customer_id = c.id"
                )
        
        # If looking for plan info
        if 'plan' in sql_lower and 'subscription_histories' in sql_lower:
            result.suggestions.append(
                "For plan details, JOIN subscription_histories with subscriptions: "
                "the subscriptions table has current_plan_handle, initial_plan_handle"
            )
        
        # MRR calculations
        if 'mrr' in sql_lower:
            if 'sum' in sql_lower and 'status' not in sql_lower:
                result.suggestions.append(
                    "For accurate MRR totals, filter by status = 'ACTIVE' and period_end IS NULL (current records)"
                )


def validate_query(sql: str) -> ValidationResult:
    """Validate a SQL query against the schema."""
    validator = QueryValidator()
    return validator.validate(sql)


def validate_and_format(sql: str) -> str:
    """Validate a query and return formatted result."""
    result = validate_query(sql)
    return result.to_json()


if __name__ == "__main__":
    # Test validation
    test_queries = [
        "SELECT * FROM subscription_histories",
        "SELECT id, mrr, status FROM subscription_histories WHERE status = 'ACTIVE'",
        "SELECT COUNT(*) FROM invalid_table",
        "DELETE FROM subscription_histories",
        """
        SELECT sh.subscription_id, sh.mrr, c.company
        FROM subscription_histories sh
        JOIN subscriptions s ON sh.subscription_id = s.id
        JOIN customers c ON s.customer_id = c.id
        WHERE sh.status = 'CANCELLED'
        LIMIT 10
        """,
    ]
    
    print("=== Query Validation Tests ===\n")
    for sql in test_queries:
        print(f"Query: {sql[:60]}...")
        result = validate_query(sql)
        print(f"Valid: {result.is_valid}")
        if result.errors:
            print(f"Errors: {result.errors}")
        if result.warnings:
            print(f"Warnings: {result.warnings}")
        if result.suggestions:
            print(f"Suggestions: {result.suggestions}")
        print()
