"""Branch end judge prompt.

Determines if a branch conversation should end based on dynamic LLM evaluation:
- Minimum 6 rounds (12 messages) before judgment
- LLM evaluates topic completion and engagement to decide:
  - Normal end when topics reach closure
  - Early end if conversation stalls or goes off-topic
  - Extension if high-value topics are still unfolding
- Flexible maximum based on quality (soft cap 20, extendable to 40 with LLM approval)
"""

from pydantic import BaseModel, Field


class BranchEndJudgeResult(BaseModel):
    """Schema for branch end judgment result."""

    should_end: bool = Field(
        description="Whether the branch should end now"
    )
    reason_type: str = Field(
        description="Type of ending: topic_closure, natural_pause, premature_end, max_rounds_reached, or extended"
    )
    summary: str = Field(
        description="Brief summary of the conversation outcome"
    )
    confidence: float = Field(
        description="Confidence score 0.0-1.0",
        ge=0.0,
        le=1.0
    )
    suggest_extend: bool = Field(
        default=False,
        description="Whether to suggest extending the conversation beyond normal limits"
    )
    suggested_extension_rounds: int = Field(
        default=0,
        description="If extending, how many additional rounds to allow (3-8 rounds)",
        ge=0,
        le=10
    )
    extension_reason: str = Field(
        default="",
        description="Why extension is suggested: topic_unfolding, high_engagement, unresolved_critical, potential_breakthrough"
    )


def build_branch_end_judge_prompt(
    branch_messages: list[dict],
    base_snapshot: dict,
    message_count: int,
    current_max_messages: int = 20,
    min_messages_before_judge: int = 12,
    absolute_max: int = 40,
) -> str:
    """Build prompt for branch end judgment.

    Args:
        branch_messages: List of branch message dicts with role, text, sequence_no
        base_snapshot: Base snapshot data
        message_count: Total message count in branch
        current_max_messages: Current maximum before forced end (starts at 20, extendable)
        min_messages_before_judge: Minimum messages before judgment (default 12 = 6 rounds)
        absolute_max: Hard limit at 40 messages

    Returns:
        Prompt text for LLM
    """
    # Format messages context
    messages_text = ""
    for m in branch_messages:
        role = m.get("sender_role", "unknown")
        text = m.get("message_text", "")
        seq = m.get("sequence_no", 0)
        messages_text += f"\n[{seq}] {role}: {text}"

    # Get base context
    session_title = base_snapshot.get("session_summary", {}).get("title", "Conversation")
    unresolved = base_snapshot.get("unresolved_state", {})
    pending_topics = unresolved.get("pending_topics", [])
    open_loops = unresolved.get("open_loops", [])

    pending_text = ""
    if pending_topics:
        pending_text = f"\nOriginal pending topics: {', '.join(pending_topics)}"
    if open_loops:
        pending_text += f"\nOriginal open loops: {', '.join(open_loops)}"

    # Build system instruction
    prompt = f"""You are an intelligent evaluator analyzing if a branched conversation should end, continue, or extend.

## Base Context
Session: {session_title}{pending_text}

## Conversation History
{messages_text}

## Technical Constraints
- Current message count: {message_count}
- Soft maximum (can extend): {current_max_messages}
- Absolute hard limit: {absolute_max}
- Minimum before judgment: {min_messages_before_judge} (threshold: 6 full rounds)

## Dynamic Evaluation Framework

Your task is to make a **dynamic judgment** about whether this conversation should:

1. **END NOW** - Topics reached natural closure or conversation quality is declining
2. **CONTINUE** - Conversation has momentum, let it run toward soft limit
3. **EXTEND** - High-value topics unfolding, grant additional rounds beyond soft limit

## Evaluation Dimensions

### A. Conversation Maturity Check
- Have at least 6 full rounds (12 messages) passed?
- Has the persona been adequately expressed?
- Is there meaningful back-and-forth, not just surface exchange?

### B. Topic Completion Assessment
- **Complete**: Pending topics from base session meaningfully addressed
- **In Progress**: Topics are unfolding well but not finished
- **Stalled**: Started but went off-track or repetitive
- **New Emerged**: Fresh topics opened that are worth exploring

### C. Engagement Quality (Critical for Extension Decision)
Rate on scale 1-10:
- **Depth**: Are we getting beyond surface level?
- **Relevance**: Connected to base snapshot themes?
- **Mutuality**: Both sides engaged, not one-sided
- **Potential**: Is there clear room for more value?

### D. Extension Worthiness (Trigger for EXTEND decision)
Consider EXTENDING if:
- Topic just started unfolding and shows promise
- High engagement with unresolved critical themes
- Potential breakthrough moments emerging
- Strong momentum that would be cut off prematurely

## Decision Rules

**END NOW (should_end = true, reason_type = "topic_closure" or "natural_pause")**:
- Topics reached meaningful closure
- Natural pause with good stopping point
- OR: Quality declining / off-topic / repetitive

**CONTINUE (should_end = false)**:
- Good momentum, topics in progress
- Not yet at soft limit
- Engagement stable or increasing

**EXTEND (should_end = false, suggest_extend = true)**:
- MUST: At or approaching soft limit ({current_max_messages})
- MUST: High engagement (7+/10)
- MUST: Critical topics still unfolding
- Extension: 3-8 additional rounds (6-16 messages)

**PREMATURE END (should_end = true, reason_type = "premature_end")**:
- Conversation stalled early
- Off-topic drift
- Low engagement despite rounds
- Cut losses and end

## Output Requirements

Return JSON with:
- `should_end`: true/false - whether to end now
- `reason_type`: one of [topic_closure, natural_pause, premature_end, max_rounds_reached]
- `summary`: 1-2 sentence summary of conversation state and outcome
- `confidence`: 0.0-1.0 confidence in decision
- `suggest_extend`: true/false - only true if at soft limit but topics worth continuing
- `suggested_extension_rounds`: 3-8 if extending (each round = 2 messages)
- `extension_reason`: if extending, one of [topic_unfolding, high_engagement, unresolved_critical, potential_breakthrough]

**Guidelines**:
- Be decisive: don't extend unless truly warranted
- Value quality over quantity: end if engagement drops
- Extend only for high-value unfolding scenarios
- At absolute_max ({absolute_max}), must end regardless"""

    return prompt


def get_branch_end_judge_schema() -> dict:
    """Get JSON schema for branch end judgment output."""
    return BranchEndJudgeResult.model_json_schema()
