# RevenueLens Architecture Diagram

---

## ASCII Art Diagram (for presentations)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           REVENUELENS ARCHITECTURE                          │
└─────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────────┐
                              │   👤 USER       │
                              │  (Finance Team) │
                              └────────┬────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            STREAMLIT UI                                     │
│  ┌──────────────┐  ┌────────────────────┐  ┌─────────────────┐              │
│  │ Report Data  │  │ Agent Conversation │  │  Query Logs     │              │
│  │    Tab       │  │       Tab          │  │     Tab         │              │
│  └──────────────┘  └────────────────────┘  └─────────────────┘              │
│                                                                              │
│  [CEO ▼] [🚀 Analyze with AI Agents]                                        │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MULTI-AGENT ORCHESTRATOR                            │
│                                                                              │
│    ┌─────────────────────┐              ┌─────────────────────┐             │
│    │   👔 FINANCE AGENT  │◄────────────►│  📊 DATA ANALYST    │             │
│    │                     │   4 Rounds   │      AGENT          │             │
│    │  • Acts as CEO/CFO  │   of Q&A     │                     │             │
│    │  • Asks questions   │              │  • Schema-aware     │             │
│    │  • Reviews answers  │              │  • Writes SQL       │             │
│    │  • Creates summary  │              │  • Returns insights │             │
│    └─────────────────────┘              └──────────┬──────────┘             │
│                                                    │                         │
└────────────────────────────────────────────────────┼─────────────────────────┘
                                                     │
                                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            AWS BEDROCK                                       │
│                     ┌─────────────────────────┐                              │
│                     │  Claude 3 Haiku Model   │                              │
│                     │  (Fast & Cost-effective)│                              │
│                     └─────────────────────────┘                              │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         QUERY ENGINE (DuckDB)                                │
│                                                                              │
│   ┌──────────────┐    Schema     ┌──────────────┐    Results                │
│   │   SQL Query  │───Validation──►│  In-Memory   │────────────►  JSON       │
│   │              │               │   Execution  │                           │
│   └──────────────┘               └──────────────┘                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              DATA LAYER                                      │
│                                                                              │
│  ┌─────────────────┐  ┌─────────────────────────┐  ┌─────────────────┐      │
│  │   REPORT DATA   │  │  SUBSCRIPTION_HISTORIES │  │   CUSTOMERS     │      │
│  │   (12 columns)  │  │      (90 columns)       │  │  (60 columns)   │      │
│  │                 │  │                         │  │                 │      │
│  │  • MRR_GROWTH   │  │  • customer_handle      │  │  • segment      │      │
│  │  • NEW          │  │  • current_plan_handle  │  │  • company      │      │
│  │  • CHURN        │  │  • mrr, status          │  │  • country      │      │
│  │  • UPGRADE      │  │  • cancel_reason        │  │  • geo          │      │
│  └─────────────────┘  └─────────────────────────┘  └─────────────────┘      │
│                                                                              │
│  ┌─────────────────┐  ┌─────────────────────────┐                           │
│  │  SUBSCRIPTIONS  │  │   MONTHLY_CALENDARS     │                           │
│  │  (200 columns)  │  │      (1 column)         │                           │
│  └─────────────────┘  └─────────────────────────┘                           │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Flow Diagram

```
┌──────────────┐
│  User clicks │
│   "Analyze"  │
└──────┬───────┘
       │
       ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   ROUND 1    │────►│   ROUND 2    │────►│   ROUND 3    │────►│   ROUND 4    │
│              │     │              │     │              │     │              │
│ CEO: Question│     │ CEO: Followup│     │ CEO: Deeper  │     │ CEO: Summary │
│      ▼       │     │      ▼       │     │      ▼       │     │              │
│ Analyst:     │     │ Analyst:     │     │ Analyst:     │     │  ✨ DONE     │
│ Query + Reply│     │ Query + Reply│     │ Query + Reply│     │              │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
```

---

## Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      COMPONENTS                              │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────────┐      ┌─────────────────┐               │
│  │ streamlit_app.py│      │ credentials.py  │               │
│  │                 │      │                 │               │
│  │ • UI rendering  │      │ • AWS auth      │               │
│  │ • Session state │      │ • Bedrock client│               │
│  │ • Tab management│      │                 │               │
│  └────────┬────────┘      └────────┬────────┘               │
│           │                        │                         │
│           ▼                        ▼                         │
│  ┌─────────────────┐      ┌─────────────────┐               │
│  │ finance_agent.py│      │data_analyst_    │               │
│  │                 │      │    agent.py     │               │
│  │ • CEO persona   │      │                 │               │
│  │ • Question gen  │      │ • Schema aware  │               │
│  │ • Summary gen   │      │ • Tool calling  │               │
│  └─────────────────┘      │ • Query exec    │               │
│                           └────────┬────────┘               │
│                                    │                         │
│                                    ▼                         │
│  ┌─────────────────┐      ┌─────────────────┐               │
│  │ schema_loader.py│      │csv_query_       │               │
│  │                 │      │    engine.py    │               │
│  │ • Load DDL      │      │                 │               │
│  │ • Parse schemas │      │ • DuckDB conn   │               │
│  │ • Validation    │      │ • SQL execution │               │
│  └─────────────────┘      │ • CSV loading   │               │
│                           └─────────────────┘               │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Mermaid Diagram (for tools like GitHub, Notion)

```mermaid
flowchart TB
    subgraph UI["🖥️ Streamlit UI"]
        A[Report Data Tab]
        B[Agent Conversation Tab]
        C[Query Logs Tab]
    end

    subgraph Agents["🤖 Multi-Agent System"]
        D[👔 Finance Agent<br/>CEO/CFO Persona]
        E[📊 Data Analyst Agent<br/>Schema-Aware]
    end

    subgraph LLM["☁️ AWS Bedrock"]
        F[Claude 3 Haiku]
    end

    subgraph Query["⚡ Query Engine"]
        G[DuckDB In-Memory]
        H[Schema Validator]
    end

    subgraph Data["💾 Data Layer"]
        I[report_data.csv]
        J[subscription_histories.csv]
        K[customers.csv]
        L[subscriptions.csv]
    end

    UI --> Agents
    D <-->|"4 Rounds"| E
    Agents --> F
    E --> Query
    Query --> Data
```

---

## Simple Box Diagram (for slides)

```
┌─────────────────────────────────────────────┐
│              USER INTERFACE                  │
│           (Streamlit Dashboard)              │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│         👔 FINANCE    ↔    📊 DATA          │
│            AGENT            ANALYST          │
│                                              │
│           (AWS Bedrock - Claude 3)           │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│            QUERY ENGINE (DuckDB)             │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│  report_data │ subscriptions │ customers    │
│              │ _histories    │              │
│              │               │              │
│          (CSV Data Files)                   │
└─────────────────────────────────────────────┘
```

---

## Tech Stack Icons (for slides)

```
┌────────────────────────────────────────────────────────────┐
│                      TECH STACK                             │
├────────────────────────────────────────────────────────────┤
│                                                             │
│   🎨 FRONTEND        🤖 AI/LLM           💾 DATABASE        │
│   ───────────        ────────           ──────────         │
│   Streamlit          AWS Bedrock         DuckDB            │
│   Python 3.10        Claude 3 Haiku      In-Memory SQL     │
│                                                             │
│   📁 DATA            🔧 TOOLS            ☁️ CLOUD           │
│   ────────           ──────              ───────           │
│   CSV Files          Schema Loader       AWS               │
│   350+ columns       Query Validator     Bedrock API       │
│                                                             │
└────────────────────────────────────────────────────────────┘
```
