# RevenueLens Demo Script
## For Screen Recording (3-5 minutes)

---

## Tools for Recording:
- **Mac**: QuickTime Player → File → New Screen Recording
- **Loom**: Free, easy sharing (loom.com)
- **OBS Studio**: Free, professional

---

## INTRO (30 seconds)

**[Show: ONE_PAGER.md or title slide]**

> "Hi, I'm presenting RevenueLens - an AI-powered report analysis tool.
>
> The problem we're solving: Chargebee has 50+ revenue reports generated daily. 
> These reports show WHAT happened - like MRR dropped $459 this month.
> But finance teams don't have time to deep-dive and understand WHY.
> 
> They need to write complex SQL, join multiple tables, and it takes 2-3 hours per report.
>
> RevenueLens solves this with multi-agent AI that analyzes reports automatically."

---

## DEMO PART 1: Show the Report (30 seconds)

**[Action: Open browser to http://127.0.0.1:8501]**

> "Here's our dashboard. On the Report Data tab, you can see the MRR Growth Report.
>
> Look at these numbers - March shows negative $459 growth, with $1,276 in churn.
>
> The question is: WHY? Which plans are churning? What are customers saying?
>
> Normally, you'd need to write SQL and query base tables. Let's see how RevenueLens does it automatically."

**[Action: Point to the data table, highlight the negative numbers]**

---

## DEMO PART 2: Start Analysis (15 seconds)

**[Action: Select "CEO" from dropdown]**

> "I'll select the CEO persona - this will ask strategic questions."

**[Action: Click "Analyze with AI Agents" button]**

> "Now watch - two AI agents will have a conversation about this data."

---

## DEMO PART 3: Watch the Conversation (90 seconds)

**[Action: Switch to "Agent Conversation" tab]**

> "The Finance Agent - acting as a CEO - is asking the first question."

**[Wait for Round 1 to complete]**

> "Now the Data Analyst agent is querying the actual base tables - 
> subscription histories, customers - to find the answer.
>
> See? It found that zendesk-starter-monthly is the top churning plan.
> This insight would normally take 30 minutes of SQL work."

**[Wait for Round 2]**

> "Round 2 - the CEO is following up, asking about cancellation reasons.
> The analyst is querying the cancel_reason column..."

**[Continue narrating as rounds progress]**

---

## DEMO PART 4: Show Query Logs (30 seconds)

**[Action: Click "Query Logs" tab]**

> "Full transparency - you can see every SQL query the agent executed.
>
> Click on any query to see the full SQL and results.
> 
> This is querying real data from our subscription_histories table - 
> which has 90 columns and thousands of rows."

**[Action: Expand one query to show SQL]**

---

## DEMO PART 5: Final Summary (30 seconds)

**[Action: Go back to Report Data tab - show the summary]**

> "Here's the final output - a comprehensive summary with:
> - Key findings: which plans are churning, why customers are leaving
> - Specific numbers: 45% of churn from one plan, 65% cite pricing
> - Recommended actions: review pricing, target SMB retention
>
> This entire analysis took about 2 minutes instead of 2 hours."

---

## CLOSING (30 seconds)

> "To recap: RevenueLens uses two AI agents working together.
> 
> The Finance Agent asks smart business questions.
> The Data Analyst agent queries base tables and returns insights.
>
> It's schema-aware, validates queries, and delivers actionable summaries.
>
> We're turning data into decisions - in minutes, not hours.
>
> Thank you!"

---

## TIPS FOR RECORDING:

1. **Before recording**: Run one full analysis so you know the timing
2. **Clean browser**: Close other tabs, use incognito mode
3. **Speak slowly**: Viewers need time to read the screen
4. **Pause**: Let each round complete before narrating
5. **Highlight**: Use mouse to point at important numbers
6. **Keep it short**: 3-5 minutes max

---

## BACKUP: If Demo Fails

If Bedrock times out during recording:
1. Have screenshots ready of a completed analysis
2. Or pre-record a successful run and voice-over it
3. Say: "Let me show you a completed analysis..." and switch to screenshots
