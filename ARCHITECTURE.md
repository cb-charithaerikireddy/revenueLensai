# Multi-Agent Report Analysis - Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER / CLI                                      │
│                         run_with_ui.py / run_analysis.py                     │
└────────────────────────────────────┬────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            ORCHESTRATOR                                      │
│                      orchestrator_with_trace.py                              │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │ • Loads report data, SQL, and metadata                              │    │
│  │ • Manages conversation rounds between agents                        │    │
│  │ • Tracks flow via FlowTracer                                        │    │
│  │ • Saves trace JSON for visualization                                │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└────────────┬─────────────────────────────────────────────┬──────────────────┘
             │                                             │
             ▼                                             ▼
┌────────────────────────────────┐       ┌────────────────────────────────────┐
│       FINANCE AGENT            │       │         DATA ANALYST AGENT          │
│       finance_agent.py         │       │       data_analyst_agent.py         │
│                                │       │                                     │
│  ┌──────────────────────────┐  │       │  ┌─────────────────────────────┐   │
│  │ Persona: CFO/CEO/Analyst │  │       │  │ Deep data analysis expert   │   │
│  │ Views report data        │  │       │  │ SQL query capabilities      │   │
│  │ Asks business questions  │  │       │  │ Statistical insights        │   │
│  │ Provides final summary   │  │       │  │ Plain English answers       │   │
│  └──────────────────────────┘  │       │  └─────────────────────────────┘   │
│                                │       │                                     │
│  Input:                        │       │  Input:                             │
│  • Report data CSV             │       │  • Question from Finance Agent      │
│  • Report SQL query            │       │  • Report context                   │
│  • Report metadata             │       │  • Conversation history             │
│  • Previous analyst response   │       │                                     │
│                                │       │  Tools:                             │
│  Output:                       │       │  • query_data(sql) - DuckDB         │
│  • Business questions OR       │       │                                     │
│  • Final summary (done)        │       │  Output:                            │
│                                │       │  • Data-driven answer               │
└───────────────┬────────────────┘       └───────────────┬─────────────────────┘
                │                                        │
                │         ┌──────────────────┐           │
                │         │  AWS BEDROCK     │           │
                └────────►│  Claude LLM      │◄──────────┘
                          │  (claude-3-haiku)│
                          └──────────────────┘
                                     │
                                     ▼
                          ┌──────────────────┐
                          │   CSV QUERY      │
                          │   ENGINE         │
                          │   (DuckDB)       │
                          │                  │
                          │ • report_data    │
                          │ • subscriptions  │
                          │ • histories      │
                          │ • calendars      │
                          └──────────────────┘
```

## Conversation Flow

```
Round 1:
┌──────────────────┐                      ┌──────────────────┐
│  Finance Agent   │                      │  Data Analyst    │
│  (CFO Persona)   │                      │                  │
└────────┬─────────┘                      └────────┬─────────┘
         │                                         │
         │  "Looking at the MRR report, I see      │
         │   a significant drop in March.          │
         │   What's driving this decline?"         │
         ├────────────────────────────────────────►│
         │                                         │
         │                                         │ Queries:
         │                                         │ - report_data
         │                                         │ - subscriptions
         │                                         │ - histories
         │                                         │
         │  "The March decline is primarily        │
         │◄────────────────────────────────────────┤
         │   due to 12 subscription cancellations  │
         │   totaling $4,500 in MRR loss..."       │
         │                                         │

Round 2:
         │                                         │
         │  "Which customer segments had           │
         │   the highest churn rate?"              │
         ├────────────────────────────────────────►│
         │                                         │
         │  "The 'Enterprise' segment showed       │
         │◄────────────────────────────────────────┤
         │   highest churn at 8.2%..."             │
         │                                         │

Round 3 (Final):
         │                                         │
         │  "[SUMMARY] Based on the analysis,      │
         │   key findings are:                     │
         │   1. March MRR dropped 15%              │
         │   2. Enterprise churn is concerning     │
         │   3. Recommend retention campaign..."   │
         │                                         │
         ▼                                         ▼
```

## Data Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA DIRECTORY                                  │
│                                  data/                                       │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────────┐   ┌──────────────────────┐   ┌──────────────────┐ │
│  │    report_data/      │   │    report_query/     │   │   report_meta/   │ │
│  │                      │   │                      │   │                  │ │
│  │ mrr_growth_          │   │ mrr_growth_          │   │ mrr_growth_      │ │
│  │   report_data.csv    │   │   query.sql          │   │   meta.json      │ │
│  │                      │   │                      │   │                  │ │
│  │ Contains:            │   │ Contains:            │   │ Contains:        │ │
│  │ • Aggregated report  │   │ • SQL that produced  │   │ • Report title   │ │
│  │ • MRR by month       │   │   the report         │   │ • Description    │ │
│  │ • Metrics/KPIs       │   │                      │   │ • Column defs    │ │
│  └──────────────────────┘   └──────────────────────┘   └──────────────────┘ │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                           base_data/                                  │   │
│  │                                                                       │   │
│  │  subscriptions.csv     subscription_histories.csv    monthly_calendars│   │
│  │  (820 rows)            (12,676 rows)                 (5,040 rows)     │   │
│  │                                                                       │   │
│  │  • Raw subscription    • Historical changes          • Calendar       │   │
│  │    records             • Activations/cancels         • Date ranges    │   │
│  │  • Customer data       • MRR changes                 • Periods        │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Flow Tracing Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             FLOW TRACER                                      │
│                           flow_tracer.py                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  FlowTrace                                                                   │
│  ├── trace_id: "mrr_growth_1710345600"                                      │
│  ├── report_id: "mrr_growth"                                                │
│  ├── started_at: "2026-03-13T10:00:00"                                      │
│  ├── total_rounds: 3                                                        │
│  │                                                                           │
│  └── steps: [                                                               │
│        ┌─────────────────────────────────────────────────────────────────┐  │
│        │ Step 1: SYSTEM - "Analysis Started"                             │  │
│        │ Step 2: SYSTEM - "Loading Data"                                 │  │
│        │ Step 3: SYSTEM - "Report Data Loaded"                           │  │
│        │ Step 4: FINANCE_AGENT - "Round 1 Question" (1250ms)             │  │
│        │ Step 5: DATA_ANALYST - "Round 1 Response" (3420ms)              │  │
│        │ Step 6: FINANCE_AGENT - "Round 2 Question" (980ms)              │  │
│        │ Step 7: DATA_ANALYST - "Round 2 Response" (2890ms)              │  │
│        │ Step 8: FINANCE_AGENT - "Final Summary" (1100ms)                │  │
│        │ Step 9: SYSTEM - "Analysis Complete"                            │  │
│        └─────────────────────────────────────────────────────────────────┘  │
│      ]                                                                       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              WEB UI                                          │
│                             web_ui.py                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                    http://localhost:8080                             │    │
│  │                                                                      │    │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐             │    │
│  │  │ Report:  │  │ Persona: │  │ Rounds:  │  │ Steps:   │             │    │
│  │  │ MRR      │  │ CFO      │  │ 3        │  │ 9        │             │    │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘             │    │
│  │                                                                      │    │
│  │  ⚙️ [1] Analysis Started                                             │    │
│  │  ⚙️ [2] Loading Data                                                 │    │
│  │  👔 [4] Round 1: Finance Agent Question          (1250ms)           │    │
│  │  📊 [5] Round 1: Data Analyst Response           (3420ms)           │    │
│  │  👔 [6] Round 2: Finance Agent Question          (980ms)            │    │
│  │  📊 [7] Round 2: Data Analyst Response           (2890ms)           │    │
│  │  👔 [8] Round 3: Final Summary                   (1100ms)           │    │
│  │                                                                      │    │
│  │  ┌─────────────────────────────────────────────────────────────┐    │    │
│  │  │ 📝 FINAL SUMMARY                                             │    │    │
│  │  │ Based on the analysis, key findings are:                     │    │    │
│  │  │ 1. March MRR declined by 15%                                 │    │    │
│  │  │ 2. Enterprise churn is the primary driver                    │    │    │
│  │  │ 3. Recommend retention campaign for Q2                       │    │    │
│  │  └─────────────────────────────────────────────────────────────┘    │    │
│  │                                                                      │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## File Structure

```
bedrock_analysis_agent/
├── data/
│   ├── report_data/          # Aggregated report CSVs
│   │   └── mrr_growth_report_data.csv
│   ├── report_query/         # SQL that produced reports
│   │   └── mrr_growth_query.sql
│   ├── report_meta/          # Report metadata (JSON)
│   │   └── mrr_growth_meta.json
│   └── base_data/            # Raw data tables
│       ├── subscriptions.csv
│       ├── subscription_histories.csv
│       └── monthly_calendars.csv
│
├── traces/                   # Flow trace JSON files
│   └── mrr_growth_1710345600.json
│
├── Core Components
│   ├── run_with_ui.py        # Main entry point with web UI
│   ├── run_analysis.py       # CLI-only entry point
│   ├── orchestrator.py       # Basic orchestrator
│   ├── orchestrator_with_trace.py  # Orchestrator with tracing
│   ├── finance_agent.py      # Finance Agent (asks questions)
│   ├── data_analyst_agent.py # Data Analyst (answers with data)
│   ├── csv_query_engine.py   # DuckDB query engine
│   ├── report_registry.py    # Report path management
│   └── credentials.py        # AWS Bedrock credentials
│
├── Visualization
│   ├── flow_tracer.py        # Flow logging/tracing
│   └── web_ui.py             # Web UI server
│
├── .env.bedrock              # AWS credentials (gitignored)
├── requirements.txt
└── README.md
```

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up AWS credentials in .env.bedrock

# 3. Run analysis with web UI
python run_with_ui.py --report-id mrr_growth --max-rounds 3

# 4. View existing traces only
python run_with_ui.py --ui-only

# 5. Open http://localhost:8080 in browser
```
