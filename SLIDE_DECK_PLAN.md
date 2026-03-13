# RevenueLens - Complete Slide Deck Plan
## For AI Voice Generation + Images

---

# SLIDE 1: TITLE SLIDE

## Visual:
**Type:** AI Generated Image
**Description:** Futuristic dashboard with glowing data visualizations, AI brain icon, dark blue theme

**AI Image Prompt:**
```
A sleek futuristic dashboard interface with glowing blue and cyan data visualizations, 
floating charts and graphs, an AI brain icon in the center, dark navy background, 
modern tech aesthetic, professional corporate style, 4K, clean minimal design
```

## Text on Slide:
```
REVENUELENS
AI-Powered Report Analysis

"From Data to Decisions in Minutes"

Hackathon 2026
```

## Voice Script:
```
Welcome to RevenueLens - an AI-powered solution that transforms how we analyze revenue reports.
Our tagline says it all: From Data to Decisions in Minutes.
```

---

# SLIDE 2: THE PROBLEM - PART 1

## Visual:
**Type:** AI Generated Image
**Description:** Overwhelmed business person surrounded by floating reports and spreadsheets

**AI Image Prompt:**
```
A stressed business professional sitting at desk, surrounded by floating holographic 
spreadsheets and reports, overwhelmed expression, papers flying around, dark office 
background with blue accent lighting, cinematic style, professional corporate setting
```

## Text on Slide:
```
THE PROBLEM

📊 50+ Revenue Reports Generated Daily
⏰ 2-3 Hours to Analyze Each Report
❌ No Time for Deep Insights
```

## Voice Script:
```
Here's the problem we're solving.

Every day at Chargebee, we generate over 50 revenue reports - MRR Growth, Churn Analysis, 
Retention metrics, and more.

Each report takes 2 to 3 hours to analyze properly. And most of the time? 
Teams simply don't have that time. Critical insights remain undiscovered.
```

---

# SLIDE 3: THE PROBLEM - PART 2 (REAL EXAMPLE)

## Visual:
**Type:** Screenshot from Demo
**Source:** Take screenshot of Report Data tab showing MRR Growth table with negative numbers highlighted

## Text on Slide:
```
REAL EXAMPLE: MRR Growth Report

March 2026: -$459 Growth
Churn: -$1,276
New: +$619

BUT... WHY?
```

## Voice Script:
```
Let me show you a real example.

This is our MRR Growth Report. March shows negative 459 dollars in growth, 
with over 1,200 dollars in churn.

The report tells us WHAT happened. But it doesn't tell us WHY.

Which plans are causing this churn? What are customers saying when they cancel? 
Which segments need attention?

To answer these questions manually takes hours of SQL queries.
```

---

# SLIDE 4: THE GAP

## Visual:
**Type:** AI Generated Image
**Description:** A visual gap/bridge between "DATA" on one side and "DECISIONS" on the other

**AI Image Prompt:**
```
A conceptual illustration showing a large gap or chasm, left side labeled DATA with 
charts and numbers, right side labeled DECISIONS with business icons, a broken bridge 
between them, dark blue background, minimalist corporate infographic style, clean design
```

## Text on Slide:
```
THE GAP

    DATA  ←——————  ?  ——————→  DECISIONS

• Reports have data
• Teams have questions  
• No time to connect them
```

## Voice Script:
```
This creates a gap between DATA and DECISIONS.

The reports have all the data. The teams have important questions. 
But there's no efficient way to connect them.

This is the gap RevenueLens closes.
```

---

# SLIDE 5: THE SOLUTION - INTRODUCING REVENUELENS

## Visual:
**Type:** AI Generated Image
**Description:** Two AI robot assistants working together, one in business suit, one as data scientist

**AI Image Prompt:**
```
Two friendly AI robots collaborating, one wearing a business suit representing CEO, 
other wearing lab coat representing data analyst, holographic data screens between them, 
futuristic office setting, blue and cyan glow, professional and approachable style, 4K
```

## Text on Slide:
```
THE SOLUTION: REVENUELENS

🤖 Multi-Agent AI Analysis

One Click → Complete Insights → Zero SQL
```

## Voice Script:
```
Our solution is RevenueLens - a multi-agent AI system.

With just one click, you get complete insights. No SQL required.

The magic? Two AI agents working together to analyze your data.
```

---

# SLIDE 6: HOW IT WORKS - TWO AGENTS

## Visual:
**Type:** Simple Diagram (create in slides or use ASCII)
```
┌─────────────────┐         ┌─────────────────┐
│  👔 FINANCE     │◄───────►│  📊 DATA        │
│     AGENT       │ 4 Rounds│    ANALYST      │
│                 │         │                 │
│ Acts as CEO     │         │ Schema-aware    │
│ Asks questions  │         │ Writes SQL      │
│ Reviews answers │         │ Returns insights│
└─────────────────┘         └─────────────────┘
```

## Text on Slide:
```
TWO AI AGENTS

FINANCE AGENT          DATA ANALYST AGENT
• Acts as CEO/CFO      • Schema-aware
• Asks questions       • Writes SQL queries
• Reviews answers      • Returns insights

       ←— 4 Rounds of Q&A —→
```

## Voice Script:
```
Here's how it works. We have two AI agents.

The Finance Agent acts like a CEO or CFO. It looks at your report and asks 
smart business questions.

The Data Analyst Agent is schema-aware. It knows all your tables, all your columns. 
It writes SQL queries and returns concise insights.

These two agents have a conversation - typically 4 rounds - going deeper with 
each question until we have complete understanding.
```

---

# SLIDE 7: ARCHITECTURE DIAGRAM

## Visual:
**Type:** Architecture Diagram (use from GENERIC_ARCHITECTURE.md)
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

## Text on Slide:
```
ARCHITECTURE

UI:        Streamlit
LLM:       AWS Bedrock (Claude 3)
Database:  DuckDB (In-Memory)
Data:      Report + Base Tables
```

## Voice Script:
```
Let me walk you through the architecture.

At the top, users interact with our Streamlit dashboard.

In the middle, two AI agents powered by AWS Bedrock communicate back and forth.

The Data Analyst queries our DuckDB engine, which loads both the report data 
and the underlying base tables.

It's simple, fast, and requires no complex infrastructure.
```

---

# SLIDE 8: DEMO - REPORT VIEW

## Visual:
**Type:** Screenshot from Demo
**Source:** Screenshot of Streamlit app showing Report Data tab with the MRR table

## Text on Slide:
```
DEMO: REPORT DATA VIEW

• Full MRR Growth Report
• Key Metrics Dashboard
• One-Click Analysis
```

## Voice Script:
```
Now let me show you the demo.

This is our dashboard. On the Report Data tab, you see the full MRR Growth Report.

Key metrics are displayed at a glance - total growth, new MRR, churn.

Notice the Analyze button on the left. One click starts the AI analysis.
```

---

# SLIDE 9: DEMO - AGENT CONVERSATION

## Visual:
**Type:** Screenshot from Demo
**Source:** Screenshot of Agent Conversation tab showing CEO question and Analyst answer

## Text on Slide:
```
DEMO: AGENT CONVERSATION

Round 1: CEO asks about top churning plans
         Analyst queries data, finds answers

Real-time conversation visible
```

## Voice Script:
```
Here's the Agent Conversation tab.

Watch how the CEO agent asks about top churning plans. The Data Analyst agent 
queries the base tables and returns specific answers with key numbers.

Each round goes deeper. The conversation is visible in real-time.
```

---

# SLIDE 10: DEMO - QUERY LOGS

## Visual:
**Type:** Screenshot from Demo
**Source:** Screenshot of Query Logs tab showing SQL queries executed

## Text on Slide:
```
DEMO: QUERY LOGS

• Every SQL query visible
• Full transparency
• Results for each query
```

## Voice Script:
```
Full transparency. The Query Logs tab shows every SQL query the agent executed.

You can expand any query to see the full SQL and results. 
Nothing is hidden - you know exactly what data was analyzed.
```

---

# SLIDE 11: DEMO - FINAL SUMMARY

## Visual:
**Type:** Screenshot from Demo
**Source:** Screenshot showing the AI Analysis Summary box with Key Findings and Actions

## Text on Slide:
```
DEMO: AI SUMMARY

✨ Key Findings
📊 Key Numbers  
✅ Recommended Actions

Complete analysis in 2 minutes
```

## Voice Script:
```
And here's the final output - a comprehensive AI Summary.

Key Findings tells you what's actually happening. Key Numbers gives specific metrics. 
And Recommended Actions tells you what to do next.

This entire analysis? About 2 minutes. Manual analysis? 2 to 3 hours.
```

---

# SLIDE 12: IMPACT & VALUE

## Visual:
**Type:** AI Generated Image OR Simple Infographic
**Description:** Before/After comparison showing time savings

**AI Image Prompt (if generating):**
```
Split screen infographic, left side showing stressed person with clock showing 3 hours, 
right side showing happy person with clock showing 2 minutes, arrows showing transformation, 
professional corporate style, blue and green colors, clean minimal design
```

## Text on Slide:
```
IMPACT

BEFORE                    AFTER
───────                   ─────
2-3 hours/report    →    2 minutes
Manual SQL          →    Zero SQL
Surface insights    →    Deep analysis
Data team needed    →    Self-service

💰 1,000+ hours saved annually
```

## Voice Script:
```
The impact is significant.

Before RevenueLens: 2 to 3 hours per report, manual SQL, surface-level insights.

After: 2 minutes, no SQL required, deep analysis with recommendations.

That's over 1,000 hours saved annually. And more importantly - 
better decisions based on insights that were never discovered before.
```

---

# SLIDE 13: CLOSING - ONE-LINE PITCH

## Visual:
**Type:** AI Generated Image
**Description:** Confident business person looking at futuristic holographic dashboard

**AI Image Prompt:**
```
Confident business professional looking at a floating holographic dashboard showing 
positive metrics and insights, futuristic office, blue glowing interface, 
successful and optimistic mood, professional corporate style, 4K cinematic
```

## Text on Slide:
```
REVENUELENS

"Turns any revenue report into 
actionable insights in minutes 
using multi-agent AI"

🚀 From Data to Decisions
```

## Voice Script:
```
To summarize:

RevenueLens turns any revenue report into actionable insights in minutes, 
using multi-agent AI.

We're closing the gap between Data and Decisions.

Thank you.
```

---

# SUMMARY: IMAGES NEEDED

## Screenshots from Demo (4 images):
1. Report Data tab - showing MRR table
2. Agent Conversation tab - showing Q&A
3. Query Logs tab - showing SQL
4. Summary output - showing final insights

## AI Generated Images (5 images):
1. **Title slide** - Futuristic dashboard with AI brain
2. **Problem slide** - Overwhelmed person with reports
3. **Gap slide** - Data vs Decisions visual gap
4. **Solution slide** - Two AI robots collaborating
5. **Impact slide** - Before/After time comparison
6. **Closing slide** - Confident person with holographic dashboard

---

# VOICE GENERATION TIPS

1. **Pace:** Medium speed, clear pronunciation
2. **Tone:** Professional but engaging
3. **Pauses:** Add 1-second pause between slides
4. **Emphasis:** Stress key numbers (2 minutes, 50+ reports, 1000 hours)
5. **Total Duration:** Aim for 5-6 minutes

## Full Script Word Count: ~650 words
## Estimated Audio Duration: ~5 minutes at normal pace
