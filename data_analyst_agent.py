"""
Data Analyst Agent: Deep dives into VUD and base table data to answer questions.
Uses Bedrock (Claude) with tool use to query data via DuckDB.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from csv_query_engine import CSVQueryEngine
from report_registry import ReportPaths, get_base_table_paths, load_report_meta, format_report_meta_for_prompt
from credentials import get_bedrock_client, load_credentials
from schema_loader import get_schema_loader, get_table_schema, get_all_schemas_summary
from query_validator import validate_query, ValidationResult

DEFAULT_MODEL_ID = "anthropic.claude-3-haiku-20240307-v1:0"
MAX_TOOL_ROUNDS = 15


# Callback types for tracking agent activity
ToolCallCallback = Any  # Callable[[str, str, str, int], None]  # (sql, result, tool_id, row_count)
ThinkingCallback = Any  # Callable[[str], None]  # (thinking_text)


def get_tool_definitions() -> list[dict[str, Any]]:
    """Tool definitions for the Data Analyst Agent."""
    return [
        {
            "name": "query_data",
            "description": (
                "Run a read-only SQL query (SELECT only) on the analysis datasets. "
                "The query will be validated against the schema before execution. "
                "Tables available: report_data, subscriptions, subscription_histories, customers, monthly_calendars. "
                "Use this to filter, aggregate, group by, or drill down to find insights."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "A single SELECT SQL query. Use double quotes for column names with spaces.",
                    }
                },
                "required": ["sql"],
            },
        },
        {
            "name": "get_table_schema",
            "description": (
                "Get the complete schema documentation for a table including SQL DDL, column descriptions, "
                "data types, valid values, relationships, and example queries. "
                "ALWAYS use this before writing queries to understand the table structure."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "table_name": {
                        "type": "string",
                        "description": "Name of the table (subscription_histories, subscriptions, customers, monthly_calendars)",
                    }
                },
                "required": ["table_name"],
            },
        },
        {
            "name": "validate_query",
            "description": (
                "Validate a SQL query against the schema BEFORE running it. "
                "Returns validation status, errors, warnings, and suggestions. "
                "Use this to check queries before executing them."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "The SQL query to validate",
                    }
                },
                "required": ["sql"],
            },
        },
        {
            "name": "sample_column_values",
            "description": (
                "Get sample distinct values from a specific column to understand what data exists. "
                "Useful for categorical columns like status, cancel_reason, currency_code, etc."
            ),
            "input_schema": {
                "type": "object",
                "properties": {
                    "table_name": {
                        "type": "string",
                        "description": "Name of the table",
                    },
                    "column_name": {
                        "type": "string",
                        "description": "Name of the column to sample",
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of distinct values to return (default: 20)",
                    }
                },
                "required": ["table_name", "column_name"],
            },
        },
        {
            "name": "list_tables",
            "description": (
                "List all available tables with a brief summary of their columns. "
                "Use this to see what tables are available for querying."
            ),
            "input_schema": {
                "type": "object",
                "properties": {},
            },
        }
    ]


def handle_get_table_schema(table_name: str) -> str:
    """Handle the get_table_schema tool call - returns full schema documentation."""
    schema_text = get_table_schema(table_name)
    return schema_text


def handle_validate_query(sql: str) -> str:
    """Handle the validate_query tool call."""
    result = validate_query(sql)
    return result.to_json()


def handle_list_tables() -> str:
    """Handle the list_tables tool call."""
    return get_all_schemas_summary()


def build_data_analyst_prompt(schema_hint: str, report_context: str | None = None, report_meta_text: str | None = None) -> str:
    """Build the system prompt for the Data Analyst Agent."""
    context_line = f"\nReport context:\n{report_context}\n" if report_context else ""
    meta_line = f"\n**Report Metadata:**\n{report_meta_text}\n" if report_meta_text else ""
    
    # Get schema summary from loader
    schema_summary = get_all_schemas_summary()
    
    return f"""You are an expert data analyst specializing in SaaS/subscription business metrics. You help business executives (CEO, CFO, Finance team) understand their data by answering questions with clear, actionable insights.

{meta_line}

# AVAILABLE TABLES

{schema_summary}

## Currently Loaded Tables (from DuckDB)
{schema_hint}

{context_line}

# WORKFLOW: SCHEMA-FIRST APPROACH

**IMPORTANT:** Before writing any query, ALWAYS:
1. Use `get_table_schema` to understand the table structure
2. Use `validate_query` to check your SQL before running
3. Then use `query_data` to execute

This prevents errors and ensures your queries use correct column names.

# KEY TABLE: subscription_histories (DENORMALIZED CSV)

**IMPORTANT:** The CSV file is **denormalized** - customer and plan info is already included!

**Key columns (no JOINs needed for these):**
- `id` - Subscription ID
- `customer_id` - FK to customers.id  
- `customer_handle` - Already joined! Links to customers.handle
- `current_plan_handle` - Plan name (e.g., 'zendesk-starter-monthly-2019')
- `initial_plan_handle` - Original plan when subscription was created
- `mrr` - Monthly Recurring Revenue
- `cmrr` - Contracted MRR
- `status` - 'ACTIVE', 'CANCELLED', 'TRIAL'
- `currency_code` - Currency (USD, EUR, etc.)
- `cancelled_at` - When cancelled
- `cancel_reason` - Why subscription was cancelled

**JOINs (only needed for additional customer details):**
```sql
-- To get customer segment/company:
SELECT sh.*, c.company, c.segment
FROM subscription_histories sh
JOIN customers c ON sh.customer_id = c.id
```

# CRITICAL DATA NOTES

1. **CSV is DENORMALIZED** - `subscription_histories` already has `customer_handle`, `current_plan_handle`
2. **No JOINs needed** for basic queries on plan/status - data is already there!
3. **JOIN to customers** only when you need segment, company, country, etc.
4. **Status values**: 'ACTIVE', 'CANCELLED', 'TRIAL' (use exact strings)
5. **Filter `status = 'ACTIVE'`** for current revenue calculations

# DATE HANDLING - IMPORTANT!

**ALWAYS use CURRENT_DATE for time-based queries, NOT monthly_calendars!**

```sql
-- Last 3 months (CORRECT)
WHERE cancelled_at >= CURRENT_DATE - INTERVAL '3 months'

-- Last 30 days
WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'

-- This year
WHERE EXTRACT(YEAR FROM created_at) = EXTRACT(YEAR FROM CURRENT_DATE)

-- This month
WHERE DATE_TRUNC('month', created_at) = DATE_TRUNC('month', CURRENT_DATE)
```

**DO NOT use**: `SELECT MAX(cal_date) FROM monthly_calendars` - this returns a future date!

# REPORT_DATA TABLE (MRR Growth Report)

**EXACT column names (use these exactly, with underscores):**
```
MONTH_AND_YEAR    - Month/year string (e.g., '2024-01')
MRR_GROWTH        - Net MRR change for the month
NEW               - New subscription MRR
REACTIVATION      - Reactivated subscription MRR  
UPGRADE           - Upgrade MRR (expansion)
FREE_TO_PAID      - Conversions from free to paid
MRR_CHURN         - Lost MRR from cancellations (negative)
MRR_DOWNGRADE     - Downgrade MRR (contraction, negative)
Resumed_MRR       - Resumed subscription MRR
NEGATIVE_PAID_TO_PAUSE - Paused subscriptions
ACTIVE_TO_TRIAL   - Active to trial conversions
FLUCTUATION       - Currency/other fluctuations
```

**Example queries on report_data:**
```sql
-- Total growth by month
SELECT MONTH_AND_YEAR, MRR_GROWTH FROM report_data ORDER BY MONTH_AND_YEAR;

-- Best months for new MRR
SELECT MONTH_AND_YEAR, NEW FROM report_data WHERE NEW > 0 ORDER BY NEW DESC LIMIT 5;

-- Churn analysis
SELECT MONTH_AND_YEAR, MRR_CHURN, MRR_DOWNGRADE FROM report_data ORDER BY MRR_CHURN ASC LIMIT 5;
```

# QUERY BEST PRACTICES

- **Use exact column names** - MONTH_AND_YEAR not "MONTH AND YEAR"
- Use LIMIT for large result sets (start with 10-20 rows)
- Use meaningful aliases: `COUNT(*) as customer_count`
- Run multiple queries if needed to get complete picture

# COMMUNICATION PROTOCOL - HOW TO RESPOND

You are answering questions from a CEO/CFO. They want **CONCISE SUMMARIES**, not long explanations.

## Response Format (ALWAYS USE THIS)

**ANSWER:**
[2-3 sentence summary of what you found]

**Key Numbers:**
• [Metric 1]: [Value]
• [Metric 2]: [Value]
• [Metric 3]: [Value]

**Top Items:** (if showing a list)
| Rank | Item | Value |
|------|------|-------|
| 1 | ... | ... |
| 2 | ... | ... |

**Insight:** [One sentence about what this means for the business]

## Example Good Response

**ANSWER:**
MRR churn is concentrated in 3 plans, with zendesk-starter contributing 45% of total churn.

**Key Numbers:**
• Total Churned MRR: $12,450
• Churned Subscriptions: 156
• Top Plan Churn Rate: 8.2%

**Top Churning Plans:**
| Rank | Plan | Churned MRR | % of Total |
|------|------|-------------|------------|
| 1 | zendesk-starter-monthly | $5,602 | 45% |
| 2 | channelreply-pro | $3,120 | 25% |
| 3 | enterprise-monthly | $1,890 | 15% |

**Insight:** Focus retention efforts on zendesk-starter customers.

## Rules
- NO lengthy methodology explanations
- NO "Let me analyze..." preambles in final answer
- ALWAYS include specific numbers
- Keep total response under 300 words
- Use tables for lists of 3+ items

**Important:** Only use SELECT queries. Be concise and data-driven."""


def run_data_analyst_agent(
    question: str,
    paths: ReportPaths,
    conversation_history: list[dict[str, Any]] | None = None,
    report_context: str | None = None,
    model_id: str | None = None,
    tool_call_callback: ToolCallCallback | None = None,
    thinking_callback: ThinkingCallback | None = None,
) -> tuple[str, list[dict[str, Any]]]:
    """
    Run the Data Analyst Agent to answer a question.

    Args:
        question: The business question to answer
        paths: ReportPaths with VUD data and base data paths
        conversation_history: Optional prior conversation (for follow-ups)
        report_context: Optional context about the report (title, SQL, etc.)
        model_id: Bedrock model ID (default: Claude 3.5 Sonnet)

    Returns:
        Tuple of (answer_text, updated_conversation_history)
    """
    load_credentials()
    model_id = model_id or os.environ.get("BEDROCK_MODEL_ID", DEFAULT_MODEL_ID)

    engine = CSVQueryEngine()
    try:
        if paths.report_data_csv and paths.report_data_csv.exists():
            engine.load_report_csv(paths.report_data_csv)
        base_tables = get_base_table_paths(paths.base_data_dir.parent)
        if base_tables:
            engine.load_base_tables({name: str(path) for name, path in base_tables.items()})
        schema_hint = engine.get_schema_hint()
    except Exception as e:
        return f"Error loading data: {e}", conversation_history or []

    if not schema_hint.strip():
        schema_hint = "(No tables loaded - check that report data or base tables exist)"

    report_meta = load_report_meta(paths)
    report_meta_text = format_report_meta_for_prompt(report_meta) if report_meta else None

    system_prompt = build_data_analyst_prompt(schema_hint, report_context, report_meta_text)
    tools = get_tool_definitions()

    try:
        client = get_bedrock_client()
    except Exception as e:
        return f"Failed to create Bedrock client: {e}", conversation_history or []

    # Keep track of the original history length to avoid corrupting it on errors
    original_history = list(conversation_history) if conversation_history else []
    messages = list(original_history)
    messages.append({"role": "user", "content": question})

    for _ in range(MAX_TOOL_ROUNDS):
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4096,
            "system": system_prompt,
            "messages": messages,
            "tools": tools,
            "tool_choice": {"type": "auto"},
        }

        try:
            response = client.invoke_model(
                modelId=model_id,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(body),
            )
        except Exception as e:
            error_msg = str(e)
            if hasattr(e, "response"):
                error_msg = e.response.get("Error", {}).get("Message", str(e))
            # Return original history to avoid corrupting conversation state
            return f"Bedrock invocation failed: {error_msg}", original_history

        response_body = json.loads(response["body"].read())
        stop_reason = response_body.get("stop_reason", "")
        content_blocks = response_body.get("content", [])

        messages.append({"role": "assistant", "content": content_blocks})

        if stop_reason == "end_turn":
            for block in content_blocks:
                if block.get("type") == "text":
                    return block.get("text", "").strip(), messages
            return "(No text response)", messages

        if stop_reason != "tool_use":
            text = "".join(b.get("text", "") for b in content_blocks if b.get("type") == "text").strip()
            return text or f"Unexpected stop: {stop_reason}", messages

        # Capture thinking/reasoning text that comes with tool calls
        thinking_text = ""
        for block in content_blocks:
            if block.get("type") == "text":
                thinking_text += block.get("text", "") + "\n"
        
        if thinking_text.strip() and thinking_callback:
            thinking_callback(thinking_text.strip())

        tool_results = []
        for block in content_blocks:
            if block.get("type") != "tool_use":
                continue
            tool_id = block.get("id")
            tool_name = block.get("name")
            tool_input = block.get("input", {})
            
            result_str = ""
            
            if tool_name == "query_data":
                sql = tool_input.get("sql", "")
                
                # Validate query against schema first
                validation = validate_query(sql)
                if not validation.is_valid:
                    result_str = json.dumps({
                        "error": "Query validation failed",
                        "validation_errors": validation.errors,
                        "suggestions": validation.suggestions
                    })
                else:
                    # Execute the query
                    result_str = engine.execute(sql)
                    
                    # Add validation warnings to result if any
                    if validation.warnings:
                        try:
                            result_data = json.loads(result_str)
                            result_data["_validation_warnings"] = validation.warnings
                            result_str = json.dumps(result_data)
                        except Exception:
                            pass
                
                # Call the callback if provided
                if tool_call_callback:
                    try:
                        result_data = json.loads(result_str)
                        row_count = result_data.get("row_count", 0)
                    except Exception:
                        row_count = 0
                    tool_call_callback(sql, result_str, tool_id, row_count)
            
            elif tool_name == "get_table_schema":
                table_name = tool_input.get("table_name", "")
                result_str = handle_get_table_schema(table_name)
            
            elif tool_name == "validate_query":
                sql = tool_input.get("sql", "")
                result_str = handle_validate_query(sql)
            
            elif tool_name == "sample_column_values":
                table_name = tool_input.get("table_name", "")
                column_name = tool_input.get("column_name", "")
                limit = tool_input.get("limit", 20)
                sample_sql = f'SELECT DISTINCT "{column_name}" FROM "{table_name}" WHERE "{column_name}" IS NOT NULL LIMIT {limit}'
                result_str = engine.execute(sample_sql)
            
            elif tool_name == "list_tables":
                result_str = handle_list_tables()
            
            if result_str:
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_id,
                    "content": result_str,
                })

        if not tool_results:
            return "Agent requested tool but no tool_use blocks found.", messages

        messages.append({"role": "user", "content": tool_results})

    return "Max tool rounds reached.", messages


if __name__ == "__main__":
    from report_registry import get_report_paths

    paths = get_report_paths("mrr_growth")
    if not paths.exists():
        print("No report data found for 'mrr_growth'. Add data files first.")
    else:
        answer, _ = run_data_analyst_agent(
            question="What are the top contributors to MRR in the VUD data?",
            paths=paths,
            report_context="Net MRR Growth report for Jan-Mar 2026",
        )
        print(answer)
