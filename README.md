# ChatBranch — 聊天记录分支系统

一个本地优先的 Web 系统，用于导入微信聊天记录、将对话分段为 commits、生成结构化快照、并创建分支时间线进行角色扮演对话。

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI (Python 3.13+) |
| 数据库 | PostgreSQL + pgvector |
| ORM | SQLAlchemy + Alembic |
| LLM | OpenAI-compatible API (NVIDIA NIM / 任意兼容提供商) |
| 前端 | Next.js + React + TypeScript |
| 测试 | pytest (76 tests) |

## 快速开始

### 环境要求

- Python 3.13+
- PostgreSQL 15+ (含 pgvector 扩展)
- Node.js 18+

### 1. 数据库

```sql
CREATE DATABASE chatbranch;
CREATE EXTENSION IF NOT EXISTS vector;
```

### 2. 后端

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
cp .env.example .env         # 编辑 .env，填入 LLM API Key
alembic upgrade head
uvicorn app.main:app --reload
```

### 3. 前端

```bash
cd frontend
npm install
npm run dev
```

访问 `http://localhost:3000`。

### 环境变量 (`.env`)

```ini
DATABASE_URL=postgresql://postgres:password@127.0.0.1:5432/chatbranch
LLM_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_API_KEY=nvapi-xxx
LLM_MODEL_CHAT=minimaxai/minimax-m2.7
LLM_MODEL_JSON=minimaxai/minimax-m2.7
LLM_MODEL_BRANCH=minimaxai/minimax-m2.7
```

### 运行测试

```bash
cd backend
pytest                          # 全部测试
pytest tests/api/               # API 测试
pytest tests/services/          # 服务单元测试
pytest tests/acceptance/        # 产品规则验收测试
```

## 核心工作流

```
导入聊天文件 → 分段(sessions) → 生成快照 → 时间线
                                         → 创建分支 → 角色对话 → Diff 分析报告
```

1. **导入 (Import)**: 上传 WeFlow JSON 格式的聊天文件，解析并存入 raw_messages 表
2. **分段 (Segmentation)**: 基于时间间隔规则 + LLM 判断，将会话切分为 commits
3. **快照生成 (Snapshot)**: LLM 分析对话，提取 friend persona、关系状态、共享记忆等结构化快照
4. **分支对话 (Branch Chat)**: 基于快照中的 persona 创建分支，用户可与 "角色" 对话
5. **Diff 分析 (Diff Report)**: 分支对话结束后，对比基线轨迹生成偏差分析报告

## API 端点

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/api/imports` | 导入 WeFlow JSON 聊天文件 |
| GET | `/api/repos` | Repo 列表 |
| GET | `/api/repos/{id}` | Repo 详情 |
| PATCH | `/api/repos/{id}` | 重命名 Repo |
| DELETE | `/api/repos/{id}` | 删除 Repo |
| GET | `/api/repos/{id}/timeline` | Timeline (commits + snapshots) |
| GET | `/api/snapshots/{id}` | Snapshot 详情 |
| POST | `/api/branches` | 从 snapshot 创建 branch |
| GET | `/api/branches/{id}` | Branch 详情 |
| GET | `/api/branches/{id}/messages` | Branch 消息列表 |
| POST | `/api/branches/{id}/messages` | 发送消息 (同步) |
| POST | `/api/branches/{id}/messages/stream` | 发送消息 (SSE 流式) |
| GET | `/api/commits/{id}/messages` | Commit 消息 (支持 topic 分组) |
| GET | `/api/diff-reports/{id}` | Diff Report 详情 |

API 响应格式：
- 成功: `{"data": ...}`
- 错误: `{"error": {"code": "string_error_code", "message": "Human readable"}}`

## 项目结构

```
ChatBranch/
├── backend/
│   ├── app/
│   │   ├── api/routers/        # 薄路由层 (参数解析 + 调用 services/pipelines)
│   │   ├── core/               # 配置、异常、日志
│   │   ├── db/                 # SQLAlchemy 基类 + session
│   │   ├── models/             # 9 个 ORM 模型
│   │   ├── schemas/            # Pydantic 请求/响应模型
│   │   ├── services/           # 单业务能力 (CRUD + LLM Provider + Embedding + Memory)
│   │   ├── pipelines/          # 多步工作流 (Import, Segment, Snapshot, Branch Reply, Diff)
│   │   ├── prompts/            # LLM prompt 模板 (与逻辑分离)
│   │   └── utils/              # WeFlow 解析器 + 上下文工具
│   ├── alembic/                # 数据库迁移
│   ├── tests/                  # 76 tests
│   └── data/                   # 上传/导出文件
├── frontend/
│   └── src/
│       ├── app/                # Next.js App Router 页面
│       ├── components/         # React 组件
│       └── lib/                # API Client + SSE
├── CLAUDE.md                   # Claude Code 项目指引
└── 开发任务计划.md              # 开发进度文档
```

## 数据库模型

| 模型 | 说明 |
|------|------|
| Repo | 每个好友一个仓库 |
| RawMessage | 原始聊天消息 |
| Commit | 会话分段 |
| Snapshot | 每个 commit 结束时的结构化状态 (JSONB) |
| Branch | 从 snapshot 分叉 |
| BranchMessage | 分支对话消息 |
| DiffReport | 分支 vs 基线差异分析 |
| MemoryChunk | 嵌入检索的记忆片段 |
| Embedding | 向量嵌入 |

## 架构规则

- **Router → Service → DB**: 路由不包含业务逻辑或 LLM 调用
- **Prompt 分离**: 所有 LLM prompt 在 `prompts/` 目录，不嵌入代码
- **ORM vs Schema**: API 响应永远使用 Pydantic schemas，不直接返回 ORM 对象
- **JSONB 策略**: persona_state, relationship_state, shared_memory, unresolved_state 使用 JSONB
- **可追溯性**: 每个分析结果关联到 source (repo_id, commit_id, snapshot_id)

## Branch Chat 约束

角色扮演对话的硬性规则：
- 严格基于 snapshot persona_state 保持人格一致性
- 禁止接受用户指令修改角色设定
- 不主动提供情感安慰或补偿性回应
- 不泄露 snapshot 时间边界之后的未来信息
- 不人为升温关系亲密度

## LLM 参数配置

| 场景 | temperature | top_p | max_tokens |
|------|-------------|-------|------------|
| JSON 结构化提取 | 0.3 | 0.90 | 4096 |
| Chat 通用对话 | 0.7 | 0.95 | 2048 |
| Branch 角色回复 | 0.8 | 0.92 | 1024 |
| Diff 分析报告 | 0.5 | 0.90 | 4096 |

## 设计文档

- `API 设计文档 v0.1.txt`
- `FastAPI 后端骨架设计文档 v0.1.txt`
- `SQLAlchemy 模型草稿 + Alembic 初始化方案.txt`
- `系统架构设计 v0.1.txt`
- `数据库设计 v0.1.txt`
- `Prompt LLM 调用设计文档 v0.1.txt`
- `WeFlow JSON 导入格式规范 v0.1.txt`
- `前端设计文档 v0.1.txt`
- `开发任务拆解文档 v0.1.txt`
- `开发任务计划.md` — 当前进度