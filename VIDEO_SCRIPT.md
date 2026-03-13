# RevenueLens - Complete Video Script
## Total Duration: 5-7 minutes

---

# PART 1: PROBLEM STATEMENT (1.5 minutes)

## [SLIDE: Title - "The Hidden Cost of Data"]

**SPEAK:**
> "Every day at Chargebee, we generate over 50 revenue reports - MRR Growth, Churn Analysis, Retention metrics, and more.
>
> These reports contain valuable data. But here's the problem..."

---

## [SLIDE: Show MRR Growth Report Data]

**SPEAK:**
> "Look at this MRR Growth report. It shows us WHAT happened - 
> March had negative $459 growth, with $1,276 in churn.
>
> But it doesn't tell us WHY.
>
> Which plans are causing this churn?
> What are customers saying when they cancel?
> Which segments need immediate attention?"

---

## [SLIDE: The Pain Points]

**SPEAK:**
> "To answer these questions, our finance team has to:
>
> ONE - Write complex SQL queries
> TWO - Join multiple tables - subscriptions, customers, histories
> THREE - Analyze the results manually
>
> This takes 2 to 3 hours PER REPORT.
>
> And here's the real cost: With limited time, most insights are NEVER discovered.
> The data exists, but decisions are made without it."

---

## [SLIDE: Problem Summary]

**SPEAK:**
> "So our problem statement is simple:
>
> We have 50+ reports with rich data, but teams don't have time 
> to deep-dive into base tables for actionable insights.
>
> The gap between DATA and DECISIONS is too wide."

---

# PART 2: PROPOSED SOLUTION (1.5 minutes)

## [SLIDE: Introducing RevenueLens]

**SPEAK:**
> "Our solution is RevenueLens - an AI-powered analysis system 
> that bridges this gap automatically.
>
> One click. Complete insights. Zero SQL required."

---

## [SLIDE: Two-Agent Architecture]

**SPEAK:**
> "Here's how it works. We use TWO AI agents that work together:
>
> FIRST - The Finance Agent.
> This agent acts as a CEO or CFO. It looks at your report 
> and asks smart business questions - just like a real executive would.
>
> SECOND - The Data Analyst Agent.
> This agent is schema-aware. It knows all your tables, all your columns.
> It writes SQL queries, executes them, and returns concise insights.
>
> These two agents have a conversation - typically 4 rounds -
> going deeper with each question until we have complete understanding."

---

## [SLIDE: What Makes It Special]

**SPEAK:**
> "What makes RevenueLens unique?
>
> ONE - It's SCHEMA-AWARE. The agent knows your exact table structures.
> No hallucinated column names. No invalid queries.
>
> TWO - It VALIDATES before executing. Every SQL is checked against the schema.
>
> THREE - It's TRANSPARENT. You can see every query, every result.
>
> FOUR - It delivers ACTIONABLE outputs. Not just data - 
> but key findings, specific numbers, and recommended actions."

---

# PART 3: ARCHITECTURE (1 minute)

## [SLIDE: Architecture Diagram]

**SPEAK:**
> "Let me walk you through the technical architecture.
>
> At the TOP - we have the Streamlit UI. 
> This is where users see reports, trigger analysis, and view results.
>
> In the MIDDLE - two AI agents powered by AWS Bedrock.
> We're using Claude 3 Haiku - it's fast and cost-effective.
> The Finance Agent asks questions.
> The Data Analyst Agent answers with data.
>
> At the BOTTOM - our data layer.
> DuckDB as an in-memory SQL engine.
> It loads the report CSV plus four base tables:
> - subscription_histories with 90 columns
> - customers with 60 columns
> - subscriptions with 200 columns
> - And monthly calendars
>
> The magic happens when the Data Analyst queries these base tables
> to answer questions that the report alone can't answer."

---

## [SLIDE: Tech Stack Summary]

**SPEAK:**
> "Quick tech stack summary:
>
> - LLM: AWS Bedrock with Claude 3 Haiku
> - Database: DuckDB for in-memory SQL
> - UI: Streamlit for real-time updates
> - Language: Python 3.10
>
> No complex infrastructure. Runs locally. Easy to deploy."

---

# PART 4: LIVE DEMO (2-3 minutes)

## [SCREEN: Open http://127.0.0.1:8501]

**SPEAK:**
> "Now let me show you RevenueLens in action.
>
> Here's our dashboard. On the left, you can see the report data.
> Net MRR Growth Report showing 12 months of data.
>
> Look at March - negative $459 growth. 
> Churn of $1,276. New MRR of only $619.
>
> Let's find out WHY."

---

## [ACTION: Select CEO persona, Click Analyze]

**SPEAK:**
> "I'll select CEO as our persona - this will focus on strategic questions.
> And click 'Analyze with AI Agents'.
>
> Now watch the Agent Conversation tab..."

---

## [SCREEN: Watch Round 1]

**SPEAK:**
> "Round 1 - The CEO agent is asking about top churning plans.
>
> The Data Analyst is now querying the subscription_histories table...
> There - it executed a query and found the results.
>
> The answer shows the breakdown of churn by plan."

---

## [SCREEN: Watch Round 2-3]

**SPEAK:**
> "Round 2 - Following up on churn trends over time.
> The analyst is running multiple queries to calculate monthly rates.
>
> Round 3 - Breaking down churn by reason.
> Now we're seeing cancellations versus downgrades.
>
> Each round goes DEEPER into the data."

---

## [SCREEN: Show Query Logs]

**SPEAK:**
> "Let me show you the Query Logs tab.
>
> Full transparency - here's every SQL query the agent executed.
> Click any query to see the full SQL and results.
>
> This is querying REAL data from our base tables."

---

## [SCREEN: Show Final Summary]

**SPEAK:**
> "And here's the final output - back on the Report Data tab.
>
> A comprehensive summary with:
> - Key Findings: What's actually happening
> - Key Numbers: Specific metrics
> - Recommended Actions: What to do next
>
> This entire analysis? About 2 minutes.
> Manual analysis? 2 to 3 hours.
>
> That's RevenueLens."

---

# PART 5: CLOSING (30 seconds)

## [SLIDE: Impact & Value]

**SPEAK:**
> "To summarize the impact:
>
> Time savings: From 2 hours to 2 minutes per report.
> That's 1,000+ hours saved annually.
>
> Better decisions: Insights that were never discovered before.
>
> Self-service: Finance teams don't need the data team for every question."

---

## [SLIDE: One-Line Pitch]

**SPEAK:**
> "RevenueLens turns any Chargebee report into actionable insights
> in minutes, not hours, using multi-agent AI.
>
> We're closing the gap between DATA and DECISIONS.
>
> Thank you!"

---

# END OF SCRIPT

---

## TIPS FOR RECORDING:

1. **Pace**: Speak slowly and clearly
2. **Pause**: After each section, pause 2 seconds
3. **Point**: Use your mouse to highlight important numbers
4. **Practice**: Run through once before recording
5. **Backup**: Have screenshots ready if demo fails

## TIMING GUIDE:
- Part 1 (Problem): 1:30
- Part 2 (Solution): 1:30
- Part 3 (Architecture): 1:00
- Part 4 (Demo): 2:30
- Part 5 (Closing): 0:30
- **Total**: ~7 minutes
