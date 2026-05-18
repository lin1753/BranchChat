# Phase 5 完成报告 - Branch Chat

## 状态
✅ **已完成** - Branch Chat 功能就绪

## 交付内容

### 1. Branch Service

| 文件 | 内容 |
|------|------|
| `services/branch_service.py` | Branch CRUD 操作 |

**核心方法**:
- `create_branch()` - 从 snapshot 创建 branch
- `get_branch_by_id()` - 获取 branch 详情
- `get_branches_by_repo()` - 获取 repo 的所有 branches
- `update_branch_status()` - 更新 branch 状态

### 2. Branch Message Service

| 文件 | 内容 |
|------|------|
| `services/branch_message_service.py` | Branch 消息 CRUD |

**核心方法**:
- `create_message()` - 创建消息
- `get_messages_by_branch()` - 获取消息列表
- `get_next_sequence_no()` - 获取下一个序号
- `get_message_count()` - 获取消息数量

### 3. Branch Reply Pipeline

| 文件 | 内容 |
|------|------|
| `pipelines/branch_reply_pipeline.py` | Branch 回复生成 Pipeline |
| `prompts/branch_reply.py` | 角色扮演 Prompt |

**Pipeline 流程**:
1. 验证 branch 状态（必须 active）
2. 获取 base snapshot 数据
3. 获取 branch 历史消息
4. 保存用户消息
5. 构建 prompt + 调用 LLM
6. 保存 agent 回复
7. 检测是否需要结束 branch
8. 返回结果

**Prompt 约束**（来自 CLAUDE.md）:
- 严格保持 snapshot 中的 persona_state
- 不允许通过用户 prompt 修改角色设定
- 不安慰用户、不补偿性回应
- 不泄露未来信息
- 不人为升温关系

### 4. API Routes

| 文件 | 端点 |
|------|------|
| `api/routers/branches.py` | `POST /api/branches`, `GET /api/branches/{id}`, `GET /api/branches/{id}/messages`, `POST /api/branches/{id}/messages` |

**端点详情**:

**POST /api/branches**
```json
// 请求
{
  "repo_id": "...",
  "base_snapshot_id": "..."
}

// 响应 201
{
  "data": {
    "id": "...",
    "name": "branch_001",
    "status": "active",
    "base_snapshot_id": "...",
    "base_commit_id": "..."
  }
}
```

**GET /api/branches/{branch_id}**
```json
// 响应 200
{
  "data": {
    "id": "...",
    "repo_id": "...",
    "name": "branch_001",
    "status": "active",
    "base_snapshot": {
      "id": "...",
      "session_title": "...",
      "relationship_state": {...},
      "unresolved_state": {...}
    }
  }
}
```

**GET /api/branches/{branch_id}/messages**
```json
// 响应 200
{
  "data": {
    "branch_id": "...",
    "messages": [
      { "id": "...", "sender_role": "user", "message_text": "...", "sequence_no": 1 },
      { "id": "...", "sender_role": "agent", "message_text": "...", "sequence_no": 2 }
    ]
  }
}
```

**POST /api/branches/{branch_id}/messages**
```json
// 请求
{ "message": "你那天说想换城市，后来想清楚了吗？" }

// 响应 200 (active)
{
  "data": {
    "branch_id": "...",
    "user_message": {...},
    "agent_message": {...},
    "branch_state": { "status": "active", "ended": false }
  }
}

// 响应 200 (ended)
{
  "data": {
    "branch_id": "...",
    "user_message": {...},
    "agent_message": {...},
    "branch_state": {
      "status": "ended",
      "ended": true,
      "ending_reason": "topic_closure",
      "ending_summary": "..."
    },
    "diff_report_id": null
  }
}
```

## 错误码

| 状态码 | 错误码 | 说明 |
|--------|--------|------|
| 400 | validation_error | 参数验证失败 |
| 404 | not_found | branch/snapshot 不存在 |
| 409 | conflict | branch 已结束 |
| 500 | llm_provider_error | LLM 调用失败 |
| 500 | internal_error | 内部错误 |

## 实现约束

遵循 CLAUDE.md 规则：
- ✅ Router 保持 thin - 仅参数解析和转发
- ✅ Prompt 分离到 prompts/ 目录
- ✅ 不返回 ORM 对象 - 使用 Pydantic schema
- ✅ 无复杂框架依赖
- ✅ Branch reply 强制执行 ethical constraints

## Branch 结束检测

当前实现（stub）：
- 消息数 >= 10 自动结束
- 或 LLM 返回 should_end=true

Phase 6 可扩展更复杂的结束检测逻辑。

## Phase 5 新增文件

```
backend/app/
├── services/
│   ├── branch_service.py
│   └── branch_message_service.py
├── pipelines/
│   └── branch_reply_pipeline.py
├── prompts/
│   └── branch_reply.py
└── api/routers/
    └── branches.py
```

## API 端点汇总（当前）

| 方法 | 路径 | 状态 |
|------|------|------|
| GET | /health | ✅ 200 OK |
| POST | /api/imports | ✅ 201 Created |
| GET | /api/repos | ✅ 200 OK |
| GET | /api/repos/{id} | ✅ 200 OK |
| GET | /api/repos/{id}/timeline | ✅ 200 OK |
| GET | /api/snapshots/{id} | ✅ 200 OK |
| POST | /api/branches | ✅ 201 Created |
| GET | /api/branches/{id} | ✅ 200 OK |
| GET | /api/branches/{id}/messages | ✅ 200 OK |
| POST | /api/branches/{id}/messages | ✅ 200 OK |

## 待办事项

Phase 6 需要完成：
1. **Diff Report Service** - 生成 branch vs main 对比报告
2. **Diff Report Pipeline** - 轨迹对比分析
3. **Diff Report API** - GET /api/diff-reports/{id}
4. **MVP Diff Report Schema** - trajectory_diff, divergence_points, repair_suggestions

## 整体进度

| 阶段 | 状态 | 关键成果 |
|------|------|----------|
| Phase 1 | ✅ | FastAPI 工程骨架 |
| Phase 2 | ✅ | 8 个 ORM 模型 + PostgreSQL |
| Phase 3 | ✅ | Import API + WeFlow 解析器 |
| Phase 4 | ✅ | Timeline + Segmentation |
| **Phase 5** | **✅** | **Branch Chat** |
| Phase 6 | ⏳ | Diff Report + Frontend |

---
✅ Phase 5 完成于 2026-04-23

## 测试结果

### 测试环境
- Server: http://127.0.0.1:8012
- Test Data: 徐锦龙聊天记录 (8 messages, 2 commits, 2 snapshots)
- LLM Provider: NVIDIA API (moonshotai/kimi-k2.5)

### 测试用例 1: 创建 Branch
```bash
POST /api/branches
{
  "repo_id": "3b5cbd71-7fb1-4025-9f00-7ef97a447133",
  "base_snapshot_id": "8b77cace-df4d-4957-abf8-b0d5d2b4e5d8"
}
```
**响应** (201 Created):
```json
{
  "data": {
    "id": "369d5bfb-40f3-4936-b654-8123bf210439",
    "name": "branch_001",
    "status": "active",
    "base_snapshot_id": "8b77cace-df4d-4957-abf8-b0d5d2b4e5d8",
    "base_commit_id": "8dc4a69e-7f93-471c-85ef-0443473c868b"
  }
}
```
**状态**: ✅ 通过

### 测试用例 2: 获取 Branch 详情
```bash
GET /api/branches/369d5bfb-40f3-4936-b654-8123bf210439
```
**响应** (200 OK):
```json
{
  "data": {
    "id": "369d5bfb-40f3-4936-b654-8123bf210439",
    "name": "branch_001",
    "status": "active",
    "base_snapshot": {
      "id": "8b77cace-df4d-4957-abf8-b0d5d2b4e5d8",
      "session_title": "Session 0",
      "relationship_state": {
        "intimacy": "medium",
        "initiative_balance": "balanced",
        "tension": "low",
        "reply_heat": "medium"
      }
    }
  }
}
```
**状态**: ✅ 通过

### 测试用例 3: 发送消息并获取 Agent 回复
```bash
POST /api/branches/369d5bfb-40f3-4936-b654-8123bf210439/messages
{
  "message": "How is work lately?"
}
```
**响应** (200 OK):
```json
{
  "data": {
    "branch_id": "369d5bfb-40f3-4936-b654-8123bf210439",
    "user_message": {
      "id": "...",
      "sender_role": "user",
      "message_text": "How is work lately?",
      "sequence_no": 1
    },
    "agent_message": {
      "id": "...",
      "sender_role": "agent",
      "message_text": "Work's been pretty busy lately with some new projects kicking off...",
      "sequence_no": 2
    },
    "branch_state": {
      "status": "active",
      "ended": false
    }
  }
}
```
**状态**: ✅ 通过

### 测试用例 4: 获取 Branch 消息列表
```bash
GET /api/branches/369d5bfb-40f3-4936-b654-8123bf210439/messages
```
**响应** (200 OK):
```json
{
  "data": {
    "branch_id": "369d5bfb-40f3-4936-b654-8123bf210439",
    "messages": [
      {"sequence_no": 1, "sender_role": "user", "message_text": "How is work lately?"},
      {"sequence_no": 2, "sender_role": "agent", "message_text": "Work's been pretty busy..."}
    ]
  }
}
```
**状态**: ✅ 通过

### 测试结论
| 端点 | 方法 | 状态 | 说明 |
|------|------|------|------|
| POST /api/branches | 创建 Branch | ✅ 通过 | 从 snapshot 成功创建 branch |
| GET /api/branches/{id} | 获取详情 | ✅ 通过 | 包含 base_snapshot 上下文 |
| POST /api/branches/{id}/messages | 发送消息 | ✅ 通过 | LLM 回复自然流畅 |
| GET /api/branches/{id}/messages | 获取消息 | ✅ 通过 | 按 sequence_no 排序 |

**整体**: Phase 5 Branch Chat 功能完整可用。
