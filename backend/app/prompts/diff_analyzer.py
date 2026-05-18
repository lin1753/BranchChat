"""Diff analyzer prompt.

Analyzes the difference between a branch conversation and its base snapshot's main timeline.
Generates trajectory diff, divergence points, communication biases, and repair suggestions.
"""

from pydantic import BaseModel, Field
from typing import List


class TrajectoryDiffItem(BaseModel):
    """Single dimension trajectory difference."""

    dimension: str = Field(
        description="Dimension name: intimacy, initiative_balance, tension, reply_heat"
    )
    main_value: str = Field(
        description="Value in main timeline"
    )
    branch_value: str = Field(
        description="Value in branch"
    )
    change_direction: str = Field(
        description="Direction: increased, decreased, stable, shifted"
    )


class DivergencePoint(BaseModel):
    """Key point where branch diverged from main."""

    title: str = Field(
        description="Brief title of the divergence point"
    )
    description: str = Field(
        description="Detailed description of what happened"
    )
    message_range: str = Field(
        description="Which messages in branch (e.g., 'messages 3-5')"
    )


class CommunicationBias(BaseModel):
    """Communication pattern that biased the conversation."""

    title: str = Field(
        description="Name of the bias pattern"
    )
    description: str = Field(
        description="How this pattern manifested"
    )
    impact: str = Field(
        description="Impact on the conversation trajectory"
    )


class RepairSuggestion(BaseModel):
    """Suggestion for improving communication."""

    title: str = Field(
        description="Brief actionable title"
    )
    description: str = Field(
        description="Detailed suggestion for what to try next time"
    )
    applies_when: str = Field(
        description="Situation where this applies"
    )


class DiffAnalyzeResult(BaseModel):
    """Schema for diff analysis output."""

    report_summary: str = Field(
        description="1-2 sentence summary of the overall comparison"
    )
    trajectory_diff: List[TrajectoryDiffItem] = Field(
        description="Comparison across dimensions"
    )
    key_divergence_points: List[DivergencePoint] = Field(
        description="2-4 key moments where branch diverged",
        min_length=0,
        max_length=4
    )
    communication_biases: List[CommunicationBias] = Field(
        description="1-3 communication patterns that influenced trajectory",
        min_length=0,
        max_length=3
    )
    repair_suggestions: List[RepairSuggestion] = Field(
        description="2-3 actionable suggestions for future conversations",
        min_length=0,
        max_length=3
    )


def build_diff_analyzer_prompt(
    base_snapshot: dict,
    branch_messages: list[dict],
    main_messages: list[dict] | None = None,
) -> str:
    """Build prompt for diff analysis.

    Args:
        base_snapshot: The snapshot that branch started from
        branch_messages: All messages in the branch conversation
        main_messages: Optional messages from main timeline after base point

    Returns:
        Prompt text for LLM
    """
    # Extract base context
    session_title = base_snapshot.get("session_summary", {}).get("title", "Unknown")
    base_summary = base_snapshot.get("session_summary", {}).get("summary", "")

    relationship = base_snapshot.get("relationship_state", {})
    intimacy = relationship.get("intimacy", "medium")
    initiative = relationship.get("initiative_balance", "balanced")
    tension = relationship.get("tension", "low")
    reply_heat = relationship.get("reply_heat", "medium")

    unresolved = base_snapshot.get("unresolved_state", {})
    pending_topics = unresolved.get("pending_topics", [])
    open_loops = unresolved.get("open_loops", [])

    # Format branch messages
    branch_text = ""
    for m in branch_messages:
        role = m.get("sender_role", "unknown")
        text = m.get("message_text", "")
        branch_text += f"\n{role}: {text}"

    # Format main messages if provided
    main_text = ""
    if main_messages:
        for m in main_messages:
            role = m.get("sender_role", "unknown")
            text = m.get("message_text", "")
            main_text += f"\n{role}: {text}"
    else:
        main_text = "(Main timeline continued with normal conversation flow after this point)"

    # Format unresolved items
    unresolved_text = ""
    if pending_topics:
        unresolved_text += f"\nPending topics at start: {', '.join(pending_topics)}"
    if open_loops:
        unresolved_text += f"\nOpen loops at start: {', '.join(open_loops)}"

    prompt = f"""You are analyzing the trajectory difference between a base conversation and a branched exploration.

## Base Snapshot Context
**Session**: {session_title}
**Summary**: {base_summary}
**Relationship state at branch start**:
- Intimacy: {intimacy}
- Initiative balance: {initiative}
- Tension: {tension}
- Reply heat: {reply_heat}
**Unresolved at branch start**:{unresolved_text}

## Branch Conversation
{branch_text}

## Main Timeline Continuation (for comparison)
{main_text}

## Analysis Task

Compare the branch conversation with what typically would have happened in the main timeline.

**Focus Areas**:

1. **Trajectory Difference** - How did the branch change compared to main?
   - Intimacy level: increased/decreased/stable?
   - Initiative balance: who led more in branch vs main?
   - Tension: did it rise, fall, or stay steady?
   - Reply heat: were responses warmer/cooler than baseline?

2. **Key Divergence Points** - Where did branch meaningfully depart?
   - Identify 2-4 specific moments where branch took a different path
   - Note what the user said or did that caused divergence
   - Describe the alternative trajectory that emerged

3. **Communication Biases** - What patterns influenced the outcome?
   - Identify 1-3 patterns (e.g., "immediate follow-up on topics", "missed open loops", "over-explaining")
   - Describe how these patterns affected the conversation
   - Use "沟通偏差" framing, not blame language

4. **Repair Suggestions** - What could work better next time?
   - Provide 2-3 actionable, specific suggestions
   - Focus on patterns, not specific lines
   - Frame as options to try, not corrections

## Output Requirements

Return structured analysis with:
- `report_summary`: Overall 1-2 sentence assessment
- `trajectory_diff`: Dimension-by-dimension comparison
- `key_divergence_points`: 2-4 key moments of divergence
- `communication_biases`: 1-3 patterns observed
- `repair_suggestions`: 2-3 actionable options

**Tone Guidelines**:
- Use professional, analytical language
- Avoid absolute psychological diagnoses
- Frame biases as "沟通偏差" not errors
- Focus on patterns, not judgment
- Keep suggestions constructive and actionable"""

    return prompt


def get_diff_analyzer_schema() -> dict:
    """Get JSON schema for diff analyzer output."""
    return DiffAnalyzeResult.model_json_schema()
