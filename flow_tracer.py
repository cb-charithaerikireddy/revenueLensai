"""
Flow Tracer: Logs and tracks what's happening at each step of the multi-agent analysis.
Provides detailed visibility into the conversation flow.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any


class StepType(str, Enum):
    SYSTEM = "system"
    FINANCE_AGENT = "finance_agent"
    DATA_ANALYST = "data_analyst"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ERROR = "error"


@dataclass
class FlowStep:
    """A single step in the analysis flow."""
    step_id: int
    step_type: StepType
    timestamp: str
    duration_ms: float | None = None
    title: str = ""
    content: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["step_type"] = self.step_type.value
        return d


@dataclass
class FlowTrace:
    """Complete trace of an analysis session."""
    trace_id: str
    report_id: str
    report_title: str
    persona: str
    started_at: str
    steps: list[FlowStep] = field(default_factory=list)
    completed_at: str | None = None
    final_summary: str = ""
    total_rounds: int = 0
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "report_id": self.report_id,
            "report_title": self.report_title,
            "persona": self.persona,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "final_summary": self.final_summary,
            "total_rounds": self.total_rounds,
            "steps": [s.to_dict() for s in self.steps],
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, default=str)


class FlowTracer:
    """Tracks and logs the multi-agent analysis flow."""
    
    def __init__(self, report_id: str, report_title: str, persona: str = "CFO"):
        self.trace = FlowTrace(
            trace_id=f"{report_id}_{int(time.time())}",
            report_id=report_id,
            report_title=report_title,
            persona=persona,
            started_at=datetime.now().isoformat(),
        )
        self._step_counter = 0
        self._step_start_time: float | None = None
        self._callbacks: list[callable] = []
    
    def add_callback(self, callback: callable) -> None:
        """Add a callback to be called on each step (for real-time updates)."""
        self._callbacks.append(callback)
    
    def _notify_callbacks(self, step: FlowStep) -> None:
        for cb in self._callbacks:
            try:
                cb(step, self.trace)
            except Exception:
                pass
    
    def _create_step(
        self,
        step_type: StepType,
        title: str,
        content: str,
        metadata: dict[str, Any] | None = None,
        duration_ms: float | None = None,
    ) -> FlowStep:
        self._step_counter += 1
        step = FlowStep(
            step_id=self._step_counter,
            step_type=step_type,
            timestamp=datetime.now().isoformat(),
            duration_ms=duration_ms,
            title=title,
            content=content,
            metadata=metadata or {},
        )
        self.trace.steps.append(step)
        self._notify_callbacks(step)
        return step
    
    def start_step(self) -> None:
        """Mark the start of a timed step."""
        self._step_start_time = time.time()
    
    def _get_duration(self) -> float | None:
        if self._step_start_time:
            duration = (time.time() - self._step_start_time) * 1000
            self._step_start_time = None
            return round(duration, 2)
        return None
    
    def log_system(self, title: str, content: str, **metadata: Any) -> FlowStep:
        """Log a system event (loading data, starting analysis, etc.)."""
        return self._create_step(StepType.SYSTEM, title, content, metadata)
    
    def log_finance_agent(self, message: str, round_num: int, is_final: bool = False) -> FlowStep:
        """Log a Finance Agent message."""
        title = f"Round {round_num}: Finance Agent {'(Final Summary)' if is_final else 'Question'}"
        return self._create_step(
            StepType.FINANCE_AGENT,
            title,
            message,
            {"round": round_num, "is_final": is_final},
            self._get_duration(),
        )
    
    def log_data_analyst(self, message: str, round_num: int) -> FlowStep:
        """Log a Data Analyst response."""
        return self._create_step(
            StepType.DATA_ANALYST,
            f"Round {round_num}: Data Analyst Response",
            message,
            {"round": round_num},
            self._get_duration(),
        )
    
    def log_tool_call(self, tool_name: str, sql: str, round_num: int) -> FlowStep:
        """Log a tool call (SQL query)."""
        return self._create_step(
            StepType.TOOL_CALL,
            f"Tool Call: {tool_name}",
            sql,
            {"tool": tool_name, "round": round_num},
        )
    
    def log_tool_result(self, result: str, row_count: int, round_num: int) -> FlowStep:
        """Log a tool result."""
        return self._create_step(
            StepType.TOOL_RESULT,
            f"Query Result ({row_count} rows)",
            result[:2000] + "..." if len(result) > 2000 else result,
            {"row_count": row_count, "round": round_num},
        )
    
    def log_error(self, error: str, context: str = "") -> FlowStep:
        """Log an error."""
        return self._create_step(StepType.ERROR, "Error", error, {"context": context})
    
    def complete(self, final_summary: str, total_rounds: int) -> FlowTrace:
        """Mark the trace as complete."""
        self.trace.completed_at = datetime.now().isoformat()
        self.trace.final_summary = final_summary
        self.trace.total_rounds = total_rounds
        return self.trace
    
    def save_trace(self, output_dir: Path | str = "traces") -> Path:
        """Save the trace to a JSON file."""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        filepath = output_dir / f"{self.trace.trace_id}.json"
        filepath.write_text(self.trace.to_json(), encoding="utf-8")
        return filepath


def print_flow_step(step: FlowStep, trace: FlowTrace) -> None:
    """Print a flow step to console with formatting."""
    icons = {
        StepType.SYSTEM: "⚙️ ",
        StepType.FINANCE_AGENT: "👔",
        StepType.DATA_ANALYST: "📊",
        StepType.TOOL_CALL: "🔧",
        StepType.TOOL_RESULT: "📋",
        StepType.ERROR: "❌",
    }
    icon = icons.get(step.step_type, "•")
    duration = f" ({step.duration_ms}ms)" if step.duration_ms else ""
    
    print(f"\n{icon} [{step.step_id}] {step.title}{duration}")
    print("-" * 50)
    
    content = step.content
    if len(content) > 500:
        content = content[:500] + "..."
    print(content)
