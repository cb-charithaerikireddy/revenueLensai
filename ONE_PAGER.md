# RevenueLens - One Pager

## Problem Statement

**"We have 50+ revenue reports with valuable data, but no time to deep-dive for insights."**

| Current State | Pain Point |
|--------------|------------|
| Reports show WHAT happened | Teams can't explore WHY |
| Base tables have answers | Requires complex SQL |
| Finance needs insights fast | Data team is bottleneck |
| Same questions every month | Manual analysis repeated |

**Example**: MRR shows -$459 churn, but which plans? Which customers? What reasons?

---

## Proposed Solution: RevenueLens

**Multi-Agent AI that analyzes reports AND base tables automatically.**

```
Report Data → Finance Agent (asks questions) → Data Analyst Agent (queries data) → Summary
```

### Two AI Agents:
1. **Finance Agent**: Acts as CEO/CFO, asks smart business questions
2. **Data Analyst Agent**: Schema-aware, writes SQL, returns insights

### Key Capabilities:
- Queries 4 base tables (350+ columns total)
- Validates SQL before execution
- 4-round deep-dive conversation
- Actionable summary with recommendations

---

## Demo Flow (5 minutes)

1. View MRR Growth Report → shows -$459 this month
2. Click "Analyze with AI Agents"
3. Watch: CEO asks "What plans are churning?"
4. Watch: Analyst queries data, finds top 5 plans
5. Watch: 4 rounds of Q&A automatically
6. See: Final summary with recommendations

---

## Impact

| Metric | Before | After |
|--------|--------|-------|
| Time per report | 2-3 hours | 5 minutes |
| SQL required | Yes | No |
| Depth of insights | Surface | Deep |
| Self-service | No | Yes |

**ROI**: ~1,000 hours/year saved = $50K+ value

---

## Tech Stack

- **LLM**: AWS Bedrock (Claude 3 Haiku)
- **Database**: DuckDB (in-memory)
- **UI**: Streamlit
- **Language**: Python

---

## One-Line Pitch

> "RevenueLens turns any Chargebee report into actionable insights in 5 minutes using multi-agent AI."
