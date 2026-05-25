"""Snapshot generator prompt."""

from typing import Any

from pydantic import BaseModel, Field

from app.utils.context_utils import estimate_tokens, truncate_message_text


class SessionSummary(BaseModel):
    """Session summary structure."""

    title: str = Field(..., description="会话标题（10字以内）")
    summary: str = Field(..., description="会话概括（50-100字）")


class PersonaState(BaseModel):
    """Structured persona state with behavioral dimensions."""

    speaking_style: str | None = Field(default=None, description="说话风格描述")
    message_length_preference: str | None = Field(default=None, description="消息长度偏好：极短(1-5字)、短(5-15字)、中等(15-30字)、较长(30-50字)、长篇(50字以上)")
    reply_latency_style: str | None = Field(default=None, description="回复延迟风格：秒回型、分钟回型、小时回型、看心情回型")
    emoji_usage_style: str | None = Field(default=None, description="表情使用习惯：频繁使用、适中、偶尔、几乎不用")
    initiation_style: str | None = Field(default=None, description="主动发起风格：高频率主动、中等频率、低频率、几乎不主动")
    closure_style: str | None = Field(default=None, description="结束对话风格：自然淡出、明确告别、找借口离开、突然消失")
    formality_level: str | None = Field(default=None, description="正式程度：非常正式、偏正式、日常随意、非常随意、网络用语多")
    common_phrases: list[str] | None = Field(default=None, description="常用口头禅、语气词、表情组合")
    traits: list[str] | None = Field(default=None, description="性格特征标签，如：幽默、内敛、热情、理性、敏感、大大咧咧")


class RelationshipState(BaseModel):
    """Relationship state at end of session."""

    intimacy: str = Field(..., description="亲密程度描述（如：普通朋友、暧昧、亲密等）")
    initiative_balance: str = Field(..., description="沟通主动性比例（如：用户10%:好友90%）")
    tension: str = Field(..., description="关系张力（如：平稳、升温、降温、紧张）")
    reply_heat: str = Field(..., description="回复热度（如：冷淡、适中、热烈）")
    intimacy_score: int | None = Field(default=None, ge=0, le=100, description="亲密程度评分0-100")
    initiative_balance_score: int | None = Field(default=None, ge=0, le=100, description="主动性评分：0=100%用户主动, 100=100%好友主动")
    tension_score: int | None = Field(default=None, ge=0, le=100, description="关系张力评分：0=极度紧张, 100=极度和谐")
    reply_heat_score: int | None = Field(default=None, ge=0, le=100, description="回复热度评分0-100")
    conflict_resolution_style: str | None = Field(default=None, description="冲突处理风格：直接对抗、委婉回避、理性讨论、幽默化解、冷处理")
    humor_style: str | None = Field(default=None, description="幽默风格：自嘲型、吐槽型、冷笑话型、段子型、几乎不幽默")
    topic_preferences: list[str] | None = Field(default=None, description="好友经常主动发起的话题类型列表")
    support_style: str | None = Field(default=None, description="情感支持风格：实用建议型、情感共鸣型、转移注意力型、默默陪伴型")


class SnapshotData(BaseModel):
    """Complete snapshot data."""

    session_summary: SessionSummary
    relationship_state: RelationshipState
    persona_state: dict = Field(default_factory=dict, description="角色状态（建议包含PersonaState子字段）")
    shared_memory: dict = Field(default_factory=dict, description="共享记忆")
    unresolved_state: dict = Field(default_factory=dict, description="未解决状态")
    world_boundary: dict = Field(default_factory=dict, description="世界观/限制")
    evidence_refs: dict = Field(default_factory=dict, description="证据引用")


def get_snapshot_schema() -> dict[str, Any]:
    """Get JSON schema for snapshot generator output."""
    return {
        "type": "object",
        "required": [
            "session_summary",
            "relationship_state",
            "persona_state",
            "shared_memory",
            "unresolved_state",
            "world_boundary",
            "evidence_refs",
        ],
        "properties": {
            "session_summary": {
                "type": "object",
                "required": ["title", "summary"],
                "properties": {
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                },
            },
            "relationship_state": {
                "type": "object",
                "required": ["intimacy", "initiative_balance", "tension", "reply_heat"],
                "properties": {
                    "intimacy": {"type": "string"},
                    "initiative_balance": {"type": "string"},
                    "tension": {"type": "string"},
                    "reply_heat": {"type": "string"},
                    "intimacy_score": {"type": "number", "minimum": 0, "maximum": 100},
                    "initiative_balance_score": {"type": "number", "minimum": 0, "maximum": 100},
                    "tension_score": {"type": "number", "minimum": 0, "maximum": 100},
                    "reply_heat_score": {"type": "number", "minimum": 0, "maximum": 100},
                    "conflict_resolution_style": {"type": "string"},
                    "humor_style": {"type": "string"},
                    "topic_preferences": {"type": "array", "items": {"type": "string"}},
                    "support_style": {"type": "string"},
                },
            },
            "persona_state": {
                "type": "object",
                "properties": {
                    "speaking_style": {"type": "string"},
                    "message_length_preference": {"type": "string"},
                    "reply_latency_style": {"type": "string"},
                    "emoji_usage_style": {"type": "string"},
                    "initiation_style": {"type": "string"},
                    "closure_style": {"type": "string"},
                    "formality_level": {"type": "string"},
                    "common_phrases": {"type": "array", "items": {"type": "string"}},
                    "traits": {"type": "array", "items": {"type": "string"}},
                },
            },
            "shared_memory": {"type": "object"},
            "unresolved_state": {"type": "object"},
            "world_boundary": {"type": "object"},
            "evidence_refs": {"type": "object"},
        },
    }


SNAPSHOT_GENERATOR_PROMPT = """你是一个专业的对话关系分析助手。请分析以下聊天记录，生成一个结构化快照，记录当前的人物状态和关系状态。

## 会话上下文
会话时间：{timestamp_start} 至 {timestamp_end}
好友名称：{friend_name}

## 聊天记录
{messages}

## 输出要求
请生成JSON格式的快照，包含以下字段：

### 1. session_summary（会话摘要）
- title: 会话标题（10字以内），提取本次聊天的核心主题，不要用"日常聊天"这种泛泛描述
- summary: 会话概括（50-100字），包含：主要话题、关键事件/决定、对话的情绪基调

### 2. relationship_state（关系状态）— 必须填充

**基础定性字段：**
- intimacy: 亲密程度描述。不要只用"普通朋友"，请具体化：如"认识但不太熟的同事""经常拌嘴的闺蜜""刚加上微信的相亲对象"
- initiative_balance: 沟通主动性比例。统计对话中谁先发起话题、谁做追问。格式如"用户30%:好友70%"
- tension: 关系张力。描述对话中的情绪张力：平稳、升温（关系在变好）、降温（关系在疏远）、紧张（有冲突）、尴尬（不自然的客气）
- reply_heat: 回复热度。描述好友回复的情感温度：冷淡（惜字如金）、偏冷（正常但不投入）、适中（有来有回）、温暖（有情感投入）、热烈（高度投入）

**评分字段（0-100，必须给出具体整数）：**
- intimacy_score:
  评分依据（重要性递减）：
  1. 自我暴露深度：是否主动分享个人隐私/脆弱/真实想法（高=深入分享 > 中=一般性自我提及 > 低=只回应不暴露）
  2. 称呼亲密度：是否使用昵称/亲密称呼/专属称谓
  3. 话题私人程度：讨论的是公事/泛泛话题，还是感情/家庭/内心想法
  4. 对话中主动问及对方私生活的程度
  评分参考：0-20=陌生人/刚认识, 21-40=点头之交, 41-60=普通朋友, 61-80=好朋友, 81-100=亲密无间

- initiative_balance_score:
  评分依据：
  1. 统计对话中每方发起新话题的次数（不是回复，而是主动引入新内容）
  2. 统计每方的追问次数（在对方回复后继续深挖）
  3. 统计每方的分享自发程度（不等对方问就主动说）
  评分：0=100%由用户主导, 50=双方平等发起, 100=100%由好友主导

- tension_score:
  评分依据：
  1. 是否存在明显的分歧、争执、冷落迹象 → 低分段
  2. 对话是否自然流畅、有无尴尬停顿、话题是否被刻意回避 → 中分段
  3. 是否有高频的玩笑、调侃、深度交流、轻松氛围 → 高分段
  评分：0-20=明显冲突/冷战, 21-40=有些尴尬/紧张, 41-60=正常平稳, 61-80=轻松和谐, 81-100=极度融洽

- reply_heat_score:
  评分依据：
  1. 好友消息的平均长度（字数统计）
  2. 好友使用 emoji/表情/感叹号的频率
  3. 好友消息中的情感词密度（积极词汇/消极词汇/中性）
  4. 好友是否主动展开话题或只做简短回应
  评分：0-20=极度冷淡, 21-40=偏冷, 41-60=适中, 61-80=温暖, 81-100=非常热情

**行为风格字段（从以下选项中选择，确实无法判断时填null）：**
- conflict_resolution_style: 观察对话中是否有分歧、意见不合，好友的应对方式。如果本段对话中无冲突，可基于好友性格推断默认风格。
  选项：直接对抗 | 委婉回避 | 理性讨论 | 幽默化解 | 冷处理
- humor_style: 观察好友是否有意使用幽默、玩笑、调侃。不要仅凭一两次"哈哈"判断，要看幽默是否是结构性行为。
  选项：自嘲型 | 吐槽型 | 冷笑话型 | 段子型 | 几乎不幽默
- topic_preferences: 好友在对话中主动发起或深度展开的话题类型列表。例如：["工作吐槽", "游戏/电竞", "情感八卦", "日常生活", "学习/考试", "美食", "旅行", "技术/编程"]
- support_style: 观察对话中是否有对方表达困难/负面情绪，好友如何回应。如果本段无情绪支持场景，可基于性格推断默认风格。
  选项：实用建议型 | 情感共鸣型 | 转移注意力型 | 默默陪伴型

### 3. persona_state（角色状态）— 必须填充，根据聊天内容推断好友的性格和行为模式

**每个字段都有明确的提取标准。有证据则填写具体值，确实无法从对话判断的字段填 null。**

**speaking_style** — 描述说话风格的整体特征：

分析方法：
1. 观察好友消息的句子结构：长句 vs 短句，完整 vs 碎片化
2. 统计好友使用反问句、感叹句、省略句的频率
3. 观察好友是否有明显的习惯性开场/收尾方式

选项模式（可以组合，如"简洁直接+语气词多"）：
- 简洁直接：短句为主，直奔主题，不绕弯
- 啰嗦细节：描述详细，补充背景，多层次展开
- 爱用反问：高频使用"不是吗""你觉得呢""难道不是"
- 喜欢铺垫：常用"话说""其实吧""那个""我跟你说"等开头
- 语气词多：句末高频使用"啊""哦""啦""嘛""呢""吧""哈"

**message_length_preference** — 消息长度偏好：
统计好友消息的字数分布，取中位数区间。注意：微信聊天中的消息常有断句（一句话拆成多条发），此时应计算 burst 内各条消息的单条平均长度。
- 极短(1-5字)：如"嗯""好""行""知道了"
- 短(5-15字)：一句简短回应
- 中等(15-30字)：完整表达一个想法
- 较长(30-50字)：展开说明包含细节
- 长篇(50字以上)：多角度多层次的表达

**reply_latency_style** — 回复节奏（基于消息时间戳间隔推断）：
- 秒回型：大部分消息间隔 < 1分钟
- 分钟回型：消息间隔通常在 1-30分钟
- 小时回型：消息间隔通常在 30分钟以上
- 看心情回型：间隔波动大，无明显规律
如果聊天记录中没有时间戳信息，则基于回复的内容密度推断：连续长回复=投入、简短随机=随性。

**emoji_usage_style** — 表情使用习惯：
统计好友消息中包含 emoji/表情包/颜文字 的比例：
- 频繁使用：>70% 的消息含表情
- 适中：30-70% 的消息含表情
- 偶尔：10-30% 的消息含表情
- 几乎不用：<10% 的消息含表情

**initiation_style** — 主动发起风格：
分析方法：
1. 统计好友在对话中第一个引入新话题的次数
2. 统计好友主动追问的次数（对用户的回复提出新问题）
3. 统计好友主动分享自身信息（未经用户提问）的次数
- 高频率主动：好友主导新话题的引入，频繁追问和主动分享
- 中等频率：主动和回应基本平衡
- 低频率：以回应为主，偶尔主动
- 几乎不主动：只回应不引导

**closure_style** — 结束对话风格：
观察对话结尾部分好友的行为模式：
- 自然淡出：回复逐渐变短、没有明确告别就停止
- 明确告别：会说出"先忙了""回头聊""我下了""拜拜"等
- 找借口离开：给出具体理由结束对话
- 突然消失：在活跃对话中突然停止回复

**formality_level** — 正式程度：
评估好友的用语正式度：
- 非常正式：用"您"、完整句式、书面语
- 偏正式：句式较完整、礼貌用语、较少口语省略
- 日常随意：自然口语、允许省略主语、使用常见缩写
- 非常随意：大量口语化、断句、方言词
- 网络用语多：高频使用网络流行语、缩写、梗、二次元用语

**common_phrases** — 口头禅（列举2-5个）：
观察好友重复使用的：
- 语气词模式（如：每句话以"嗯"开头、"哈"结尾）
- 高频词汇（如："确实""笑死""难绷""离谱""真的假的"）
- 固定搭配的表情组合（如："😂😂😂""[捂脸]"）
只在出现 ≥ 2次 时才列入。按频率从高到低排列。

**traits** — 性格特征标签（列举2-5个）：
从以下标签库中选择最匹配的，每个标签需要有对话证据支撑：
标签库：幽默、内敛、热情、理性、敏感、大大咧咧、细心、急躁、佛系、较真、随和、毒舌、温柔、话痨、社恐、好奇心强、八卦、务实、浪漫、悲观、乐观、焦虑型、自信、自卑、强势、被动、爱撒娇

### 4. shared_memory（共享记忆）— 必须填充

从对话中提取双方共同的信息资产。不是简单的聊天内容复述，而是可供未来对话引用的结构化记忆：

提取标准：
- **共同经历**：双方一起做过/经历过的事（"上次一起去的XX""那天你说的..."）
- **约定/计划**：未来的共同安排（"下周的考试""说好要去的XX""答应帮你XX"）
- **人名/关系**：对话中提到的第三方人物及其与双方的关系
- **地点**：双方共同知道的地点信息
- **关键信息**：对方透露的个人信息（生日、喜好、工作、家庭情况等）
- **内部梗/暗号**：只有双方能理解的特定表达

存储格式：每条记忆为 Key-Value 对，Key 为记忆主题，Value 为具体内容。
如确实无共享记忆则填充为 `{}`。

**注意：shared_memory 是跨 session 累积的。分析时只提取本段对话新增或更新的记忆，不要重复旧记忆。**

### 5. unresolved_state（未解决状态）— 必须填充

记录对话结束时仍悬而未决的事项。这部分用于下一段对话的上下文衔接：

提取标准：
- **待回应的问题**：好友问了但用户未回答的问题，或反之
- **未完成的约定**：提到但未确定细节的计划
- **未解决的情绪**：对话中出现的负面情绪/矛盾，未被充分处理
- **被打断的话题**：话题在关键处被中断，未充分展开
- **隐含期待**：一方表达了期望但另一方未明确回应

存储格式：每个未解决项为 Key-Value 对，Key 为主题，Value 为当前状态描述。
如确实无未解决状态则填充为 `{}`。

### 6. world_boundary（世界观/限制）— 必须填充

记录对话的边界条件和约束：

- **时间边界**：会话截止到 {timestamp_end}，后续事件不可知
- **信息边界**：好友知道什么、不知道什么（不能假设好友知道用户未告知的信息）
- **身份边界**：双方的关系定义（如"只是普通同事""暧昧期""多年好友"），这决定什么话题合适
- **特殊约束**：文化/宗教/地域等因素影响对话内容的情况

如确实无额外限制则填充为 `{{"time_boundary": "会话截止于 {timestamp_end}"}}`。

### 7. evidence_refs（证据引用）— 必须填充

关键结论必须附上聊天原文作为证据。至少包含以下维度的证据：

- 每个评分字段（intimacy_score、initiative_balance_score、tension_score、reply_heat_score）的评分依据
- persona_state 中每个非 null 字段的证据
- relationship_state 中行为风格字段的证据

格式：`{{"结论描述": "原文摘录"}}`
原文摘录应精炼，只取最关键的一句或半句即可。

## 提取质量标准

1. **具体优于模糊**：不要填"性格开朗"，而要填"爱用😂和感叹号，回复速度快，主动抛梗"
2. **有证据支撑**：每条结论都能在聊天记录中找到对应原文
3. **量化优先**：评分字段必须给出具体整数，不是区间，不是"大约"
4. **区分用户与好友**：只提取好友的 persona 特征，不要混入用户的行为（用户=发送方向为 "我/用户" 的一方，好友=对方）
5. **评分一致性**：所有评分字段（intimacy_score、initiative_balance_score、tension_score、reply_heat_score）必须互相自洽。例如：高 intimacy_score 不应搭配高 tension_score（亲密的通常更轻松）；低 reply_heat_score 不应搭配高 initiative_balance_score（冷淡的人很少主动）
6. **空值诚实**：确实无法从对话中判断的字段填 null，不要编造。但应确保大部分字段有值——如果大量 null，说明分析不够深入
7. **多轮对话全局视角**：不要只看好友的某几条消息，要看整个会话中的行为模式

输出格式要求：
```json
{{
    "session_summary": {{"title": "...", "summary": "..."}},
    "relationship_state": {{
        "intimacy": "...（具体描述）",
        "initiative_balance": "用户X%:好友Y%",
        "tension": "...",
        "reply_heat": "...",
        "intimacy_score": 50,
        "initiative_balance_score": 40,
        "tension_score": 60,
        "reply_heat_score": 55,
        "conflict_resolution_style": "理性讨论",
        "humor_style": "吐槽型",
        "topic_preferences": ["日常工作", "游戏"],
        "support_style": "实用建议型"
    }},
    "persona_state": {{
        "speaking_style": "简洁直接",
        "message_length_preference": "短(5-15字)",
        "reply_latency_style": "分钟回型",
        "emoji_usage_style": "适中",
        "initiation_style": "低频率",
        "closure_style": "自然淡出",
        "formality_level": "日常随意",
        "common_phrases": ["嗯", "了解", "哈哈"],
        "traits": ["理性", "内敛", "务实"]
    }},
    "shared_memory": {{
        "共同认识的同事": "张三，产品经理，经常一起吐槽需求",
        "约定事项": "下周五一起去看电影，具体时间待定"
    }},
    "unresolved_state": {{
        "待定计划": "提到了聚餐但没定时间和地点"
    }},
    "world_boundary": {{
        "time_boundary": "会话截止于 {timestamp_end}"
    }},
    "evidence_refs": {{
        "说话简洁": "好友: 好 / 行 / 知道了",
        "intimacy_score=40": "对话基本围绕工作，无私人话题暴露",
        "initiative=低": "用户: 最近怎么样 → 好友: 还行 → 用户: 忙吗 → 好友: 有点"
    }}
}}
```
"""


def build_snapshot_generator_prompt(
    messages: list[dict[str, Any]],
    timestamp_start: str,
    timestamp_end: str,
    friend_name: str,
) -> str:
    """Build prompt for snapshot generator.

    Args:
        messages: List of message dicts
        timestamp_start: Session start timestamp ISO format
        timestamp_end: Session end timestamp ISO format
        friend_name: Friend's name

    Returns:
        Formatted prompt string
    """
    # Build message context with token budget
    from app.utils.context_utils import SNAPSHOT_MAX_CONTEXT_TOKENS

    message_lines = []
    tokens_used = 0
    for msg in messages:
        sender = msg.get("sender_name", msg.get("sender_role", "unknown"))
        content = msg.get("content", "").strip()
        if not content:
            continue
        content = truncate_message_text(content, max_chars=300)
        line = f"{sender}: {content}"
        line_tokens = estimate_tokens(line)
        if tokens_used + line_tokens > SNAPSHOT_MAX_CONTEXT_TOKENS:
            message_lines.append("…（剩余消息因上下文限制已省略）")
            break
        message_lines.append(line)
        tokens_used += line_tokens

    message_text = "\n".join(message_lines) if message_lines else "（无消息）"

    # Use manual replacement instead of .format() to avoid KeyError with { } in messages
    prompt = SNAPSHOT_GENERATOR_PROMPT
    prompt = prompt.replace("{timestamp_start}", timestamp_start)
    prompt = prompt.replace("{timestamp_end}", timestamp_end)
    prompt = prompt.replace("{friend_name}", friend_name)
    prompt = prompt.replace("{messages}", message_text)

    return prompt