"""
Streamlit UI for Multi-Agent Report Analysis
"""
import streamlit as st
import pandas as pd
import time
import threading
from datetime import datetime
from pathlib import Path
import sys

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from report_registry import get_report_paths, load_report_meta
from credentials import load_credentials

# Page config
st.set_page_config(
    page_title="Multi-Agent Report Analysis",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS - Option C: Minimal Dark Theme
st.markdown("""
<style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    
    /* Agent conversation cards - Dark minimal style */
    .agent-finance {
        background-color: #1e293b;
        padding: 1.25rem;
        border-radius: 8px;
        border-left: 4px solid #f97316;
        margin: 1rem 0;
        color: #f1f5f9;
    }
    .agent-finance .agent-label {
        color: #f97316;
        font-weight: 600;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 0.75rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .agent-finance .agent-content {
        color: #e2e8f0;
        line-height: 1.7;
        font-size: 0.95rem;
    }
    
    .agent-analyst {
        background-color: #1e293b;
        padding: 1.25rem;
        border-radius: 8px;
        border-left: 4px solid #06b6d4;
        margin: 1rem 0;
        color: #f1f5f9;
    }
    .agent-analyst .agent-label {
        color: #06b6d4;
        font-weight: 600;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-bottom: 0.75rem;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .agent-analyst .agent-content {
        color: #e2e8f0;
        line-height: 1.7;
        font-size: 0.95rem;
    }
    
    /* Thinking box - subtle cyan */
    .thinking-box {
        background-color: #0f172a;
        padding: 1rem;
        border-radius: 6px;
        border-left: 3px solid #0ea5e9;
        margin: 0.75rem 0;
        font-size: 0.9rem;
        color: #94a3b8;
        font-style: italic;
    }
    .thinking-box .thinking-label {
        color: #0ea5e9;
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
        font-style: normal;
    }
    
    /* Query box */
    .query-box {
        background-color: #0f172a;
        color: #e2e8f0;
        padding: 1rem;
        border-radius: 8px;
        font-family: 'Monaco', 'Menlo', 'Consolas', monospace;
        margin: 0.5rem 0;
        overflow-x: auto;
        font-size: 0.85rem;
        border: 1px solid #334155;
    }
    
    /* Summary box - gradient */
    .summary-box {
        background: linear-gradient(135deg, #1e3a5f 0%, #0f172a 100%);
        border: 1px solid #22d3ee;
        color: #f1f5f9;
        padding: 1.5rem;
        border-radius: 12px;
        margin: 1rem 0;
    }
    .summary-box h4 {
        color: #22d3ee;
        margin-bottom: 1rem;
    }
    
    /* Round header */
    .round-header {
        background-color: #334155;
        color: #f1f5f9;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        display: inline-block;
        margin: 1.5rem 0 0.5rem 0;
    }
    
    .metric-card {
        background-color: #1e293b;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
        border: 1px solid #334155;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'analysis_running' not in st.session_state:
    st.session_state.analysis_running = False
if 'conversations' not in st.session_state:
    st.session_state.conversations = []
if 'query_logs' not in st.session_state:
    st.session_state.query_logs = []
if 'thinking_logs' not in st.session_state:
    st.session_state.thinking_logs = []
if 'final_summary' not in st.session_state:
    st.session_state.final_summary = None
if 'current_round' not in st.session_state:
    st.session_state.current_round = 0
if 'status' not in st.session_state:
    st.session_state.status = 'idle'
if 'persona' not in st.session_state:
    st.session_state.persona = 'CEO'
if 'finance_history' not in st.session_state:
    st.session_state.finance_history = []
if 'analyst_history' not in st.session_state:
    st.session_state.analyst_history = []


def load_report_data():
    """Load the MRR growth report data."""
    paths = get_report_paths('mrr_growth')
    if paths.report_data_csv and paths.report_data_csv.exists():
        df = pd.read_csv(paths.report_data_csv)
        return df
    return None


def run_single_round(persona: str):
    """Run a single round of the analysis - called incrementally."""
    from finance_agent import run_finance_agent
    from data_analyst_agent import run_data_analyst_agent
    import json
    
    paths = get_report_paths('mrr_growth')
    report_meta = load_report_meta(paths)
    report_title = report_meta.get("name", "MRR Growth") if report_meta else "MRR Growth"
    report_context = f"Report: {report_title}"
    
    round_num = st.session_state.current_round
    max_rounds = 4
    
    def on_tool_call(sql: str, result: str, tool_id: str, row_count: int):
        st.session_state.query_logs.append({
            "timestamp": datetime.now().isoformat(),
            "round": round_num,
            "sql": sql,
            "result_preview": result[:500] if len(result) > 500 else result,
            "row_count": row_count,
        })
    
    def on_thinking(thinking_text: str):
        st.session_state.thinking_logs.append({
            "timestamp": datetime.now().isoformat(),
            "round": round_num,
            "thinking": thinking_text,
        })
    
    try:
        # Get the last analyst response if any
        analyst_response = None
        analyst_msgs = [c for c in st.session_state.conversations if c["agent"] == "analyst"]
        if analyst_msgs:
            analyst_response = analyst_msgs[-1]["message"]
        
        # Finance Agent asks
        question, new_finance_history, is_done = run_finance_agent(
            paths=paths,
            conversation_history=st.session_state.get('finance_history', []),
            analyst_response=analyst_response,
            report_title=report_title,
            persona=persona,
        )
        st.session_state.finance_history = new_finance_history
        
        st.session_state.conversations.append({
            "round": round_num,
            "agent": "finance",
            "agent_name": persona,
            "message": question,
            "is_summary": is_done,
        })
        
        if is_done or "SUMMARY:" in question.upper():
            st.session_state.final_summary = question
            st.session_state.status = 'completed'
            st.session_state.analysis_running = False
            return
        
        # Data Analyst answers
        answer, new_analyst_history = run_data_analyst_agent(
            question=question,
            paths=paths,
            conversation_history=st.session_state.get('analyst_history', []),
            report_context=report_context,
            tool_call_callback=on_tool_call,
            thinking_callback=on_thinking,
        )
        st.session_state.analyst_history = new_analyst_history
        
        st.session_state.conversations.append({
            "round": round_num,
            "agent": "analyst",
            "agent_name": "Data Analyst",
            "message": answer,
        })
        
        # Check if we should continue
        if round_num >= max_rounds:
            # Generate final summary
            generate_final_summary()
        else:
            st.session_state.current_round = round_num + 1
            
    except Exception as e:
        st.session_state.status = 'error'
        st.session_state.final_summary = f"Error: {str(e)}"
        st.session_state.analysis_running = False
        import traceback
        traceback.print_exc()


def generate_final_summary():
    """Generate the final summary after all rounds."""
    import json
    from credentials import get_bedrock_client
    
    analyst_answers = [c["message"] for c in st.session_state.conversations if c["agent"] == "analyst"]
    all_insights = "\n\n---\n\n".join(analyst_answers)
    
    try:
        client = get_bedrock_client()
        
        summary_request = f"""Based on all findings below, provide a comprehensive SUMMARY:

{all_insights}

Format:
**SUMMARY:**
Key Findings:
• [Finding 1]
• [Finding 2]
• [Finding 3]

Recommended Actions:
• [Action 1]
• [Action 2]"""
        
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2048,
            "messages": [{"role": "user", "content": summary_request}],
        }
        
        response = client.invoke_model(
            modelId="anthropic.claude-3-haiku-20240307-v1:0",
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        response_body = json.loads(response["body"].read())
        summary_text = response_body.get("content", [{}])[0].get("text", "Analysis completed.")
        
        st.session_state.final_summary = summary_text
    except Exception as e:
        st.session_state.final_summary = f"Analysis completed after {st.session_state.current_round} rounds.\n\nKey insights from the analysis are shown in the conversation tab."
    
    st.session_state.status = 'completed'
    st.session_state.analysis_running = False


def start_analysis(persona: str):
    """Initialize and start the analysis."""
    st.session_state.analysis_running = True
    st.session_state.conversations = []
    st.session_state.query_logs = []
    st.session_state.thinking_logs = []
    st.session_state.final_summary = None
    st.session_state.current_round = 1
    st.session_state.status = 'running'
    st.session_state.persona = persona
    st.session_state.finance_history = []
    st.session_state.analyst_history = []


# Main UI
st.markdown("# 🤖 Multi-Agent Report Analysis")

# Sidebar
with st.sidebar:
    st.markdown("### Analysis Controls")
    
    persona = st.selectbox(
        "Select Persona",
        ["CEO", "CFO", "VP Sales"],
        format_func=lambda x: f"👔 {x}" if x == "CEO" else f"💰 {x}" if x == "CFO" else f"📈 {x}",
        disabled=st.session_state.analysis_running
    )
    
    if st.session_state.analysis_running:
        st.button("🔄 Analyzing...", disabled=True, use_container_width=True)
        st.progress(st.session_state.current_round / 4)
        st.caption(f"Round {st.session_state.current_round} of 4")
    else:
        if st.button("🚀 Analyze with AI Agents", type="primary", use_container_width=True):
            load_credentials()
            start_analysis(persona)
            st.rerun()
    
    st.markdown("---")
    st.markdown("### Status")
    
    status_colors = {
        'idle': '⚪',
        'running': '🔵',
        'completed': '🟢',
        'error': '🔴'
    }
    st.markdown(f"{status_colors.get(st.session_state.status, '⚪')} **{st.session_state.status.title()}**")
    
    if st.session_state.conversations:
        st.metric("Conversations", len(st.session_state.conversations))
    if st.session_state.query_logs:
        st.metric("Queries Executed", len(st.session_state.query_logs))

# Main content tabs
tab1, tab2, tab3 = st.tabs(["📊 Report Data", "💬 Agent Conversation", "🔧 Query Logs"])

with tab1:
    # Show summary if available
    if st.session_state.final_summary and st.session_state.status == 'completed':
        st.markdown("### ✨ AI Analysis Summary")
        st.markdown(f"""<div class="summary-box">{st.session_state.final_summary}</div>""", unsafe_allow_html=True)
        st.markdown("---")
    
    st.markdown("### Net MRR Growth Report")
    
    df = load_report_data()
    if df is not None:
        # Format the dataframe for display
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "MONTH_AND_YEAR": st.column_config.TextColumn("Month"),
                "MRR_GROWTH": st.column_config.NumberColumn("MRR Growth", format="$%.2f"),
                "NEW": st.column_config.NumberColumn("New", format="$%.2f"),
                "UPGRADE": st.column_config.NumberColumn("Upgrade", format="$%.2f"),
                "MRR_CHURN": st.column_config.NumberColumn("Churn", format="$%.2f"),
                "MRR_DOWNGRADE": st.column_config.NumberColumn("Downgrade", format="$%.2f"),
            }
        )
        
        # Quick metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            total_growth = df['MRR_GROWTH'].astype(float).sum()
            st.metric("Total MRR Growth", f"${total_growth:,.2f}")
        with col2:
            total_new = df['NEW'].astype(float).sum()
            st.metric("Total New MRR", f"${total_new:,.2f}")
        with col3:
            total_churn = df['MRR_CHURN'].astype(float).sum()
            st.metric("Total Churn", f"${total_churn:,.2f}")
        with col4:
            avg_growth = df['MRR_GROWTH'].astype(float).mean()
            st.metric("Avg Monthly Growth", f"${avg_growth:,.2f}")
    else:
        st.error("Report data not found")

with tab2:
    if not st.session_state.conversations:
        st.info("💬 Click 'Analyze with AI Agents' to start the multi-agent analysis")
    else:
        current_round = 0
        for conv in st.session_state.conversations:
            round_num = conv.get("round", 0)
            
            # Show round header when round changes
            if round_num != current_round:
                current_round = round_num
                st.markdown(f'<div class="round-header">ROUND {round_num}</div>', unsafe_allow_html=True)
            
            if conv["agent"] == "finance":
                # Format message with line breaks
                message_html = conv['message'].replace('\n', '<br>')
                st.markdown(f"""
                <div class="agent-finance">
                    <div class="agent-label">👔 {conv['agent_name']}</div>
                    <div class="agent-content">{message_html}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                # Show thinking for this round
                round_thinking = [t for t in st.session_state.thinking_logs if t.get("round") == round_num]
                if round_thinking:
                    with st.expander(f"💭 View Data Analyst's Thinking Process"):
                        for t in round_thinking:
                            thinking_html = t['thinking'].replace('\n', '<br>')
                            st.markdown(f"""
                            <div class="thinking-box">
                                <div class="thinking-label">💭 THINKING</div>
                                {thinking_html}
                            </div>
                            """, unsafe_allow_html=True)
                
                # Format message with line breaks
                message_html = conv['message'].replace('\n', '<br>')
                st.markdown(f"""
                <div class="agent-analyst">
                    <div class="agent-label">📊 Data Analyst</div>
                    <div class="agent-content">{message_html}</div>
                </div>
                """, unsafe_allow_html=True)

with tab3:
    if not st.session_state.query_logs:
        st.info("🔧 SQL queries executed by the Data Analyst will appear here")
    else:
        st.markdown(f"**{len(st.session_state.query_logs)} queries executed**")
        
        for i, query in enumerate(st.session_state.query_logs, 1):
            with st.expander(f"Query {i} (Round {query['round']}) - {query['row_count']} rows"):
                st.markdown("**SQL:**")
                st.code(query['sql'], language='sql')
                st.markdown("**Result Preview:**")
                st.text(query['result_preview'])

# Run analysis incrementally
if st.session_state.analysis_running and st.session_state.status == 'running':
    with st.spinner(f"Round {st.session_state.current_round}: Agents analyzing..."):
        run_single_round(st.session_state.get('persona', 'CEO'))
    st.rerun()
