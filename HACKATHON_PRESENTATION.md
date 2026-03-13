# RevenueLens: AI-Powered Report Analysis
## Hackathon Presentation

---

# SLIDE 1: The Problem

## "We Have Data, But No Time for Insights"

### Current Reality at Chargebee:
- **50+ revenue reports** generated daily (MRR Growth, Churn, Retention, etc.)
- Finance teams **spend 2-3 hours** manually analyzing each report
- Deep insights require **joining base tables** (subscriptions, customers, histories)
- Critical questions go **unanswered** due to time constraints

### The Pain Points:
| Problem | Impact |
|---------|--------|
| Manual SQL queries for every question | Slow decision-making |
| No time to explore "why" behind numbers | Missed opportunities |
| Requires technical expertise | Bottleneck on data team |
| Same analysis repeated monthly | Wasted resources |

---

# SLIDE 2: Real Example

## MRR Growth Report Shows: **-$459 This Month**

### What Finance Team Sees:
```
Month       | MRR Growth | Churn    | New
2026-03     | -$459      | -$1,276  | $619
2026-02     | -$675      | -$2,164  | $820
```

### Questions They CAN'T Answer Quickly:
- Which **plans** are causing the most churn?
- What are the **top cancellation reasons**?
- Which **customer segments** are growing vs churning?
- Are there **patterns** in the churned customers?

### Why? 
- Need to write complex SQL
- Join subscription_histories + customers + plans
- Takes **30-60 minutes per question**

---

# SLIDE 3: Our Solution

## RevenueLens: Multi-Agent AI Analysis

### One Click. Complete Insights. Zero SQL.

```
┌─────────────────────────────────────────────────────────┐
│                    REPORT DATA                          │
│         (MRR Growth, Churn, Revenue Reports)            │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                  FINANCE AGENT (CEO/CFO)                │
│   "What are the top plans contributing to churn?"       │
│   "Which customer segments need attention?"             │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                  DATA ANALYST AGENT                     │
│   • Understands table schemas                           │
│   • Writes & validates SQL queries                      │
│   • Queries base tables (subscriptions, customers)      │
│   • Returns concise, actionable insights                │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              COMPREHENSIVE SUMMARY                      │
│   Key Findings + Numbers + Recommended Actions          │
└─────────────────────────────────────────────────────────┘
```

---

# SLIDE 4: How It Works

## Two AI Agents Working Together

### 1. Finance Agent (CEO/CFO Persona)
- Reviews the report data
- Asks **business questions** like a real executive
- Follows up based on answers
- Provides **final summary** with recommendations

### 2. Data Analyst Agent
- **Schema-aware**: Knows all table structures
- **Writes SQL** to answer questions
- Queries **base tables** for deep insights:
  - `subscription_histories` (90 columns)
  - `customers` (60 columns) 
  - `subscriptions` (200 columns)
- Returns **concise summaries** with key numbers

### The Magic: 4-Round Conversation
```
Round 1: CEO asks about top churn drivers
         Analyst queries data, finds top 5 plans
         
Round 2: CEO asks about cancellation reasons
         Analyst finds: 65% cite "Too Expensive"
         
Round 3: CEO asks about customer segments
         Analyst finds: SMB segment has 3x churn rate
         
Round 4: Final Summary with actionable insights
```

---

# SLIDE 5: Demo - What You See

## Beautiful Streamlit Dashboard

### Tab 1: Report Data
- Full MRR Growth report displayed
- Key metrics: Total Growth, New MRR, Churn
- One-click "Analyze with AI" button

### Tab 2: Agent Conversation
- Real-time conversation between agents
- See CEO questions and Analyst answers
- Expandable "Thinking Process" view
- Dark theme, professional UI

### Tab 3: Query Logs
- Every SQL query executed
- Row counts and results
- Full transparency into analysis

### Final Output:
```
✨ AI Analysis Summary

Key Findings:
• zendesk-starter-monthly accounts for 45% of churn ($5,602)
• Primary cancel reason: "Too Expensive" (65% of cancellations)
• SMB segment has 3x higher churn than Enterprise

Recommended Actions:
• Review pricing for starter plans
• Create retention campaign for SMB customers
• Investigate competitor offerings
```

---

# SLIDE 6: Key Features

## What Makes RevenueLens Special

| Feature | Benefit |
|---------|---------|
| **Schema-Aware AI** | Agent knows exact column names, types, relationships |
| **Query Validation** | SQL checked before execution - no errors |
| **Multi-Round Dialogue** | Deep exploration, not just one question |
| **Executive Personas** | CEO, CFO, VP Sales - different focus areas |
| **Transparent Process** | See all queries, thinking, reasoning |
| **Actionable Output** | Summary with specific recommendations |

### Technical Highlights:
- **AWS Bedrock** with Claude 3 Haiku (fast, cost-effective)
- **DuckDB** for in-memory SQL on CSVs
- **Streamlit** for real-time UI
- **No infrastructure needed** - runs locally

---

# SLIDE 7: Impact & Results

## Time Savings & Better Decisions

### Before RevenueLens:
- 2-3 hours to analyze one report
- Limited to surface-level insights
- Requires data team involvement

### After RevenueLens:
- **5 minutes** for complete analysis
- Deep insights from base tables
- Self-service for finance team

### ROI Calculation:
```
Weekly report analysis: 10 reports × 2 hours = 20 hours
With RevenueLens:       10 reports × 5 min  = 50 minutes

Time Saved: 19+ hours per week
Annual Savings: ~1,000 hours = $50,000+ (analyst time)
```

### Better Decisions:
- Identify churn patterns **immediately**
- Spot revenue opportunities **proactively**
- Data-driven recommendations **automatically**

---

# SLIDE 8: Architecture

## Technical Stack

```
┌─────────────────────────────────────────────────────────┐
│                    STREAMLIT UI                         │
│            (Real-time dashboard, dark theme)            │
└────────────────────────┬────────────────────────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  Finance    │  │    Data     │  │   Query     │
│   Agent     │  │   Analyst   │  │   Engine    │
│  (Bedrock)  │  │  (Bedrock)  │  │  (DuckDB)   │
└─────────────┘  └─────────────┘  └─────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                    DATA LAYER                           │
│  report_data.csv | subscription_histories.csv           │
│  customers.csv   | subscriptions.csv                    │
└─────────────────────────────────────────────────────────┘
```

### Tech Stack:
- **LLM**: AWS Bedrock (Claude 3 Haiku)
- **Database**: DuckDB (in-memory SQL)
- **UI**: Streamlit
- **Language**: Python 3.10

---

# SLIDE 9: Future Roadmap

## What's Next for RevenueLens

### Phase 2: Enhanced Intelligence
- [ ] Support all 50+ Chargebee reports
- [ ] Custom persona creation
- [ ] Automated weekly insights email

### Phase 3: Predictive Analytics
- [ ] Churn prediction integration
- [ ] Revenue forecasting
- [ ] Anomaly detection alerts

### Phase 4: Enterprise Features
- [ ] Multi-tenant support
- [ ] Role-based access
- [ ] Audit logging
- [ ] API for integration

### Vision:
> "Every Chargebee report comes with AI-powered insights, 
>  turning data into decisions in seconds, not hours."

---

# SLIDE 10: Demo Time!

## Live Demonstration

### What We'll Show:
1. **Load** the MRR Growth Report
2. **Select** CEO persona
3. **Click** "Analyze with AI Agents"
4. **Watch** the conversation unfold in real-time
5. **Review** the final summary and recommendations
6. **Explore** the SQL queries executed

### Try It Yourself:
```bash
cd bedrock_analysis_agent
python3 -m streamlit run streamlit_app.py
```

Open: **http://localhost:8501**

---

# SLIDE 11: Team & Questions

## Built for Chargebee Hackathon 2026

### The Problem We Solved:
> Revenue reports have data, but teams don't have time 
> to deep-dive for actionable insights.

### Our Solution:
> RevenueLens - Multi-agent AI that analyzes reports 
> and base tables, delivering executive summaries in minutes.

### Key Innovation:
- Two AI agents collaborating (Finance + Data Analyst)
- Schema-aware query generation
- Real-time transparent analysis

---

## Thank You! Questions?

### Resources:
- Code: `bedrock_analysis_agent/`
- Docs: `ARCHITECTURE.md`
- This Deck: `HACKATHON_PRESENTATION.md`
