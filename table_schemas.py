"""
Comprehensive table schema documentation for the Data Analyst Agent.
Provides detailed metadata about tables, columns, relationships, and business context.
"""
from __future__ import annotations

from typing import Any

TABLE_SCHEMAS: dict[str, dict[str, Any]] = {
    "subscription_histories": {
        "description": "Historical record of all subscription states and changes. Each row represents a subscription at a point in time.",
        "purpose": "Analyze subscription lifecycle, churn patterns, plan changes, and MRR movements",
        "row_count_estimate": "~25,000 rows",
        "primary_key": "id",
        "foreign_keys": {
            "customer_id": "customers.id"
        },
        "key_columns": {
            "id": {
                "type": "INTEGER",
                "description": "Unique subscription history record ID"
            },
            "handle": {
                "type": "STRING",
                "description": "Unique subscription handle/identifier (e.g., 'AzZcjBTdnsoGE2X9y')"
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customers table"
            },
            "initial_plan_handle": {
                "type": "STRING",
                "description": "Plan handle when subscription was first created (e.g., 'zendesk-starter-monthly')"
            },
            "current_plan_handle": {
                "type": "STRING",
                "description": "Current plan handle - use this to analyze plan distribution"
            },
            "currency_code": {
                "type": "STRING",
                "description": "Currency code (USD, EUR, etc.)"
            },
            "mrr": {
                "type": "DECIMAL",
                "description": "Monthly Recurring Revenue in cents (divide by 100 for dollars)"
            },
            "cmrr": {
                "type": "DECIMAL", 
                "description": "Contracted MRR - committed revenue including future periods"
            },
            "status": {
                "type": "STRING",
                "description": "Subscription status",
                "valid_values": {
                    "ACTIVE": "Currently active and billing",
                    "CANCELLED": "Subscription has been cancelled",
                    "TRIAL": "In trial period, not yet activated",
                    "PAUSED": "Temporarily paused",
                    "NON_RENEWING": "Active but will not renew"
                }
            },
            "cmrr_sub_status": {
                "type": "STRING",
                "description": "Detailed MRR movement status for analytics"
            },
            "created_at": {
                "type": "TIMESTAMP",
                "description": "When subscription was created"
            },
            "activated_at": {
                "type": "TIMESTAMP",
                "description": "When subscription was activated (trial ended, started paying)"
            },
            "cancelled_at": {
                "type": "TIMESTAMP",
                "description": "When subscription was cancelled (NULL if not cancelled)"
            },
            "cancel_reason": {
                "type": "STRING",
                "description": "Reason for cancellation (NO_CARD, FRAUD, NOT_PAID, etc.)"
            },
            "current_term_start": {
                "type": "TIMESTAMP",
                "description": "Start of current billing period"
            },
            "current_term_end": {
                "type": "TIMESTAMP",
                "description": "End of current billing period"
            },
            "trial_start": {
                "type": "TIMESTAMP",
                "description": "When trial started"
            },
            "trial_end": {
                "type": "TIMESTAMP",
                "description": "When trial ends/ended"
            },
            "billing_period": {
                "type": "INTEGER",
                "description": "Number of billing period units"
            },
            "billing_period_unit": {
                "type": "STRING",
                "description": "Billing frequency (MONTH, YEAR)"
            },
            "plan_quantity": {
                "type": "INTEGER",
                "description": "Number of plan units (seats, users, etc.)"
            },
            "plan_unit_price": {
                "type": "DECIMAL",
                "description": "Price per unit in cents"
            },
            "plan_amount": {
                "type": "DECIMAL",
                "description": "Total plan amount in cents"
            }
        },
        "common_queries": [
            "-- Count subscriptions by status\nSELECT status, COUNT(*) as count FROM subscription_histories GROUP BY status ORDER BY count DESC",
            "-- Cancelled subscriptions by plan\nSELECT current_plan_handle, COUNT(*) as cancel_count FROM subscription_histories WHERE status = 'CANCELLED' GROUP BY current_plan_handle ORDER BY cancel_count DESC LIMIT 10",
            "-- Recent cancellations\nSELECT handle, current_plan_handle, cancelled_at, cancel_reason FROM subscription_histories WHERE status = 'CANCELLED' ORDER BY cancelled_at DESC LIMIT 20"
        ]
    },
    
    "customers": {
        "description": "Customer master data including contact info, segmentation, and business attributes.",
        "purpose": "Customer demographics, segmentation analysis, acquisition tracking",
        "row_count_estimate": "~12,000 rows",
        "primary_key": "id",
        "key_columns": {
            "id": {
                "type": "INTEGER",
                "description": "Unique customer ID"
            },
            "handle": {
                "type": "STRING",
                "description": "Unique customer handle (e.g., '16CVt6Sn8lCn8JNZ')"
            },
            "first_name": {
                "type": "STRING",
                "description": "Customer first name"
            },
            "last_name": {
                "type": "STRING",
                "description": "Customer last name"
            },
            "email": {
                "type": "STRING",
                "description": "Customer email address"
            },
            "company": {
                "type": "STRING",
                "description": "Company/organization name"
            },
            "country": {
                "type": "STRING",
                "description": "Country code or name"
            },
            "segment": {
                "type": "STRING",
                "description": "Customer segment (Enterprise, SMB, etc.)"
            },
            "geo": {
                "type": "STRING",
                "description": "Geographic region"
            },
            "business_type": {
                "type": "STRING",
                "description": "Type of business"
            },
            "business_vertical": {
                "type": "STRING",
                "description": "Industry vertical"
            },
            "customer_type": {
                "type": "STRING",
                "description": "Type of customer relationship"
            },
            "acquisition_channel": {
                "type": "STRING",
                "description": "How customer was acquired (WEB, DIRECT, PARTNER)"
            },
            "acquisition_cost": {
                "type": "DECIMAL",
                "description": "Cost to acquire this customer"
            },
            "created_at": {
                "type": "TIMESTAMP",
                "description": "When customer record was created"
            },
            "channel": {
                "type": "STRING",
                "description": "Sales/signup channel (WEB, DIRECT)"
            }
        },
        "common_queries": [
            "-- Customer count by segment\nSELECT segment, COUNT(*) as count FROM customers GROUP BY segment ORDER BY count DESC",
            "-- Customers by country\nSELECT country, COUNT(*) as count FROM customers WHERE country IS NOT NULL AND country != '' GROUP BY country ORDER BY count DESC LIMIT 10",
            "-- Customer acquisition over time\nSELECT DATE_TRUNC('month', created_at) as month, COUNT(*) as new_customers FROM customers GROUP BY month ORDER BY month DESC LIMIT 12"
        ]
    },
    
    "subscriptions": {
        "description": "Current subscription state with plan details, pricing, and billing info. Wider table with denormalized plan data.",
        "purpose": "Current subscription analysis, plan pricing, billing details",
        "row_count_estimate": "~800 rows",
        "primary_key": "id",
        "foreign_keys": {
            "customer_id": "customers.id",
            "plan_id": "plans (embedded)"
        },
        "key_columns": {
            "id": {
                "type": "INTEGER",
                "description": "Unique subscription ID"
            },
            "handle": {
                "type": "STRING",
                "description": "Subscription handle"
            },
            "customer_id": {
                "type": "INTEGER",
                "description": "Foreign key to customers"
            },
            "plan_id": {
                "type": "INTEGER",
                "description": "Plan ID"
            },
            "state": {
                "type": "INTEGER",
                "description": "Subscription state code (20=active, etc.)"
            },
            "quantity": {
                "type": "INTEGER",
                "description": "Number of units subscribed"
            },
            "currency": {
                "type": "STRING",
                "description": "Currency code"
            },
            "created_at": {
                "type": "TIMESTAMP",
                "description": "When subscription was created"
            },
            "activated_at": {
                "type": "TIMESTAMP",
                "description": "When subscription was activated"
            },
            "cancelled_at": {
                "type": "TIMESTAMP",
                "description": "When cancelled (if applicable)"
            },
            "name": {
                "type": "STRING",
                "description": "Plan name (e.g., 'Business USD Monthly')"
            },
            "code": {
                "type": "STRING",
                "description": "Plan code (e.g., 'Business-USD-Monthly')"
            },
            "price": {
                "type": "DECIMAL",
                "description": "Plan price in cents"
            },
            "plan_amount": {
                "type": "DECIMAL",
                "description": "Total subscription amount"
            },
            "actual_plan_amount": {
                "type": "DECIMAL",
                "description": "Actual amount after discounts"
            },
            "period": {
                "type": "INTEGER",
                "description": "Billing period length"
            },
            "period_unit": {
                "type": "INTEGER",
                "description": "Billing period unit (200=month, etc.)"
            },
            "curr_term_start": {
                "type": "TIMESTAMP",
                "description": "Current term start date"
            },
            "curr_term_end": {
                "type": "TIMESTAMP",
                "description": "Current term end date"
            }
        },
        "common_queries": [
            "-- Active subscriptions by plan\nSELECT name, COUNT(*) as sub_count, SUM(actual_plan_amount)/100.0 as total_revenue FROM subscriptions GROUP BY name ORDER BY total_revenue DESC",
            "-- Subscription distribution\nSELECT state, COUNT(*) as count FROM subscriptions GROUP BY state"
        ]
    },
    
    "report_data": {
        "description": "MRR Growth report aggregated data by month. Contains the key MRR metrics.",
        "purpose": "Monthly MRR analysis, growth tracking, churn measurement",
        "primary_key": "MONTH_AND_YEAR",
        "key_columns": {
            "MONTH_AND_YEAR": {
                "type": "STRING",
                "description": "Month identifier (e.g., 'Jan 2026', 'Feb 2026')"
            },
            "MRR_GROWTH": {
                "type": "DECIMAL",
                "description": "Net MRR growth = NEW + REACTIVATION + UPGRADE + FREE_TO_PAID - MRR_CHURN - MRR_DOWNGRADE"
            },
            "NEW": {
                "type": "DECIMAL",
                "description": "MRR from new customers"
            },
            "REACTIVATION": {
                "type": "DECIMAL",
                "description": "MRR from reactivated customers"
            },
            "UPGRADE": {
                "type": "DECIMAL",
                "description": "MRR increase from plan upgrades"
            },
            "FREE_TO_PAID": {
                "type": "DECIMAL",
                "description": "MRR from free users converting to paid"
            },
            "MRR_CHURN": {
                "type": "DECIMAL",
                "description": "MRR lost from cancelled subscriptions (negative value)"
            },
            "MRR_DOWNGRADE": {
                "type": "DECIMAL",
                "description": "MRR lost from plan downgrades (negative value)"
            },
            "Resumed_MRR": {
                "type": "DECIMAL",
                "description": "MRR from resumed subscriptions"
            },
            "FLUCTUATION": {
                "type": "DECIMAL",
                "description": "MRR changes from quantity/price fluctuations"
            }
        },
        "common_queries": [
            "-- Monthly MRR overview\nSELECT * FROM report_data ORDER BY MONTH_AND_YEAR DESC",
            "-- Total MRR metrics\nSELECT SUM(MRR_GROWTH) as total_growth, SUM(NEW) as total_new, SUM(MRR_CHURN) as total_churn FROM report_data",
            "-- Best/worst months\nSELECT MONTH_AND_YEAR, MRR_GROWTH FROM report_data ORDER BY MRR_GROWTH DESC LIMIT 3"
        ]
    },
    
    "monthly_calendars": {
        "description": "Calendar dimension table with monthly dates for time-based analysis.",
        "purpose": "Date dimension for time-series joins and analysis",
        "key_columns": {
            "cal_date": {
                "type": "TIMESTAMP",
                "description": "Calendar date (end of month timestamps)"
            }
        }
    }
}


# Relationship mappings for JOINs
TABLE_RELATIONSHIPS = {
    "subscription_histories -> customers": {
        "join": "subscription_histories.customer_id = customers.id",
        "description": "Link subscriptions to customer details"
    },
    "subscriptions -> customers": {
        "join": "subscriptions.customer_id = customers.id",
        "description": "Link active subscriptions to customer details"
    }
}


# Common analysis patterns
ANALYSIS_PATTERNS = {
    "churn_analysis": {
        "description": "Analyze customer churn patterns",
        "queries": [
            {
                "name": "Churn by plan",
                "sql": """SELECT current_plan_handle, COUNT(*) as churn_count 
                          FROM subscription_histories 
                          WHERE status = 'CANCELLED' 
                          GROUP BY current_plan_handle 
                          ORDER BY churn_count DESC LIMIT 10"""
            },
            {
                "name": "Churn reasons",
                "sql": """SELECT cancel_reason, COUNT(*) as count 
                          FROM subscription_histories 
                          WHERE status = 'CANCELLED' AND cancel_reason IS NOT NULL
                          GROUP BY cancel_reason 
                          ORDER BY count DESC"""
            },
            {
                "name": "Churned customer details",
                "sql": """SELECT c.company, c.country, c.segment, sh.current_plan_handle, sh.mrr, sh.cancelled_at
                          FROM subscription_histories sh
                          JOIN customers c ON sh.customer_id = c.id
                          WHERE sh.status = 'CANCELLED'
                          ORDER BY sh.cancelled_at DESC LIMIT 20"""
            }
        ]
    },
    "segment_analysis": {
        "description": "Break down metrics by customer segment",
        "queries": [
            {
                "name": "Revenue by segment",
                "sql": """SELECT c.segment, COUNT(DISTINCT sh.id) as sub_count, SUM(sh.mrr)/100.0 as total_mrr
                          FROM subscription_histories sh
                          JOIN customers c ON sh.customer_id = c.id
                          WHERE sh.status = 'ACTIVE'
                          GROUP BY c.segment
                          ORDER BY total_mrr DESC"""
            },
            {
                "name": "Customers by geo",
                "sql": """SELECT geo, COUNT(*) as customer_count
                          FROM customers
                          WHERE geo IS NOT NULL AND geo != ''
                          GROUP BY geo
                          ORDER BY customer_count DESC"""
            }
        ]
    },
    "plan_analysis": {
        "description": "Analyze plan distribution and performance",
        "queries": [
            {
                "name": "Active plans",
                "sql": """SELECT current_plan_handle, COUNT(*) as sub_count, SUM(mrr)/100.0 as total_mrr
                          FROM subscription_histories
                          WHERE status = 'ACTIVE'
                          GROUP BY current_plan_handle
                          ORDER BY total_mrr DESC LIMIT 15"""
            },
            {
                "name": "Plan changes (upgrades/downgrades)",
                "sql": """SELECT initial_plan_handle, current_plan_handle, COUNT(*) as count
                          FROM subscription_histories
                          WHERE initial_plan_handle != current_plan_handle
                          GROUP BY initial_plan_handle, current_plan_handle
                          ORDER BY count DESC LIMIT 20"""
            }
        ]
    },
    "mrr_drivers": {
        "description": "Understand what's driving MRR changes",
        "queries": [
            {
                "name": "Monthly MRR components",
                "sql": """SELECT MONTH_AND_YEAR, NEW, REACTIVATION, UPGRADE, 
                          FREE_TO_PAID, MRR_CHURN, MRR_DOWNGRADE, MRR_GROWTH
                          FROM report_data 
                          ORDER BY MONTH_AND_YEAR DESC"""
            },
            {
                "name": "New vs Churn ratio",
                "sql": """SELECT MONTH_AND_YEAR, NEW, ABS(MRR_CHURN) as churn,
                          CASE WHEN MRR_CHURN != 0 THEN NEW / ABS(MRR_CHURN) ELSE NULL END as ratio
                          FROM report_data"""
            }
        ]
    }
}


def get_schema_documentation() -> str:
    """Generate comprehensive schema documentation for the agent prompt."""
    lines = []
    lines.append("## TABLE SCHEMA DOCUMENTATION\n")
    
    for table_name, schema in TABLE_SCHEMAS.items():
        lines.append(f"### {table_name}")
        lines.append(f"**Purpose:** {schema.get('description', 'N/A')}")
        if schema.get('row_count_estimate'):
            lines.append(f"**Size:** {schema['row_count_estimate']}")
        if schema.get('primary_key'):
            lines.append(f"**Primary Key:** {schema['primary_key']}")
        if schema.get('foreign_keys'):
            fks = ', '.join([f"{k} -> {v}" for k, v in schema['foreign_keys'].items()])
            lines.append(f"**Foreign Keys:** {fks}")
        
        lines.append("\n**Key Columns:**")
        for col_name, col_info in schema.get('key_columns', {}).items():
            col_type = col_info.get('type', 'UNKNOWN')
            col_desc = col_info.get('description', '')
            lines.append(f"  - `{col_name}` ({col_type}): {col_desc}")
            
            # Add valid values if present
            if 'valid_values' in col_info:
                for val, val_desc in col_info['valid_values'].items():
                    lines.append(f"      - '{val}': {val_desc}")
        
        lines.append("")
    
    # Add relationships
    lines.append("## TABLE RELATIONSHIPS (for JOINs)")
    for rel_name, rel_info in TABLE_RELATIONSHIPS.items():
        lines.append(f"- **{rel_name}**: `{rel_info['join']}`")
    lines.append("")
    
    return "\n".join(lines)


def get_analysis_patterns_documentation() -> str:
    """Generate documentation of common analysis patterns."""
    lines = []
    lines.append("## COMMON ANALYSIS PATTERNS\n")
    
    for pattern_name, pattern_info in ANALYSIS_PATTERNS.items():
        lines.append(f"### {pattern_name.replace('_', ' ').title()}")
        lines.append(f"{pattern_info['description']}\n")
        
        for query in pattern_info['queries']:
            lines.append(f"**{query['name']}:**")
            lines.append(f"```sql\n{query['sql'].strip()}\n```\n")
    
    return "\n".join(lines)


def get_full_schema_context() -> str:
    """Get complete schema context for the agent."""
    return get_schema_documentation() + "\n" + get_analysis_patterns_documentation()


if __name__ == "__main__":
    print(get_full_schema_context())
