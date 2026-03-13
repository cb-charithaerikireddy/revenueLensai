# RevenueLens 🔍

**AI-Powered Report Analysis using Multi-Agent System**

> Turn any revenue report into actionable insights in minutes, not hours.

## Overview

RevenueLens uses two AI agents working together to analyze revenue reports:

- **Finance Agent**: Acts as CEO/CFO, asks smart business questions
- **Data Analyst Agent**: Schema-aware, writes SQL, returns insights

## Features

- ✅ One-click analysis of any report
- ✅ Schema-aware query generation
- ✅ Real-time agent conversation view
- ✅ Full query transparency
- ✅ Actionable summaries with recommendations

## Architecture

```
        USER
          │
          ▼
    STREAMLIT UI
          │
    ┌─────┴─────┐
    ▼           ▼
 FINANCE    DATA ANALYST
  AGENT ◄──► AGENT
              │
              ▼
         AWS BEDROCK
         + DuckDB
              │
              ▼
        REPORT DATA
        + BASE TABLES
```

## Tech Stack

- **UI**: Streamlit
- **LLM**: AWS Bedrock (Claude 3 Haiku)
- **Database**: DuckDB (In-Memory SQL)
- **Language**: Python 3.10+

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure AWS Credentials

```bash
cp .env.example .env.bedrock
# Edit .env.bedrock with your AWS credentials
```

### 3. Add Your Data

Place your CSV files:
- `data/report_data/` - Report CSVs
- `data/base_data/` - Base table CSVs (subscriptions, customers, etc.)

### 4. Run the App

```bash
python3 -m streamlit run streamlit_app.py --server.port 8501
```

Open http://localhost:8501

## Usage

1. View your report data on the **Report Data** tab
2. Select a persona (CEO, CFO, VP Sales)
3. Click **"Analyze with AI Agents"**
4. Watch the conversation unfold on the **Agent Conversation** tab
5. Review SQL queries on the **Query Logs** tab
6. Get your summary with key findings and recommendations

## Project Structure

```
revenuelens/
├── streamlit_app.py      # Main Streamlit UI
├── finance_agent.py      # Finance/CEO agent
├── data_analyst_agent.py # Data analyst agent
├── csv_query_engine.py   # DuckDB query engine
├── schema_loader.py      # Schema documentation loader
├── query_validator.py    # SQL validation
├── credentials.py        # AWS credential management
├── data/
│   ├── report_data/      # Report CSVs
│   ├── base_data/        # Base table CSVs
│   └── report_meta/      # Report metadata
└── docs/
    ├── ARCHITECTURE.md
    ├── HACKATHON_PRESENTATION.md
    └── VIDEO_SCRIPT.md
```

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Hackathon Presentation](HACKATHON_PRESENTATION.md)
- [Video Script](VIDEO_SCRIPT.md)
- [Slide Deck Plan](SLIDE_DECK_PLAN.md)

## License

Internal use only - Chargebee

## Author

Built for Chargebee Hackathon 2026
