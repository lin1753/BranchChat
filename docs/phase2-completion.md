# Phase 2 完成报告 - 数据库底座

## 状态
✅ **已完成** - 数据库模型与连接全部就绪

## 交付内容

### 1. ORM 模型（8 个核心表）

| 表名 | 模型文件 | 说明 | 关键字段 |
|------|----------|------|----------|
| **repos** | `app/models/repo.py` | 仓库（每个好友一个） | name, friend_name, status |
| **upload_files** | `app/models/upload_file.py` | 上传的文件记录 | original_filename, parse_status |
| **raw_messages** | `app/models/raw_message.py` | 原始聊天消息 | sender_role, message_text, sent_at |
| **commits** | `app/models/commit.py` | 会话提交（时间线节点） | branch_name, ending_type, title |
| **snapshots** | `app/models/snapshot.py` | 会话状态快照 | session_summary, relationship_state (JSONB) |
| **branches** | `app/models/branch.py` | 分支（聊天模拟） | base_snapshot_id, status |
| **branch_messages** | `app/models/branch_message.py` | 分支中的消息 | sender_role, sequence_no |
| **diff_reports** | `app/models/diff_report.py` | 差异分析报告 | trajectory_diff, repair_suggestions (JSONB) |

### 2. 数据库设计特点

**索引设计**（提升查询性能）：
- `uq_raw_messages_repo_sequence` - 消息序号唯一性
- `idx_raw_messages_repo_sent_at` - 按时间查询消息
- `uq_commits_repo_branch_index` - Commit 索引唯一性
- `idx_commits_repo_branch_time` - 按时间范围查询 Commits
- `idx_snapshots_repo_branch_time` - Snapshot 时间查询
- `uq_branches_repo_name` - 分支名唯一性
- `uq_branch_messages_branch_sequence` - 分支消息序号唯一性

**JSONB 动态字段**（灵活 Schema）：
- `session_summary` - 会话摘要
- `relationship_state` - 关系状态（亲密度、主动性等）
- `persona_state` - 人格状态
- `shared_memory` - 共享记忆
- `unresolved_state` - 未完成话题
- `world_boundary` - 世界边界（限制知识范围）
- `evidence_refs` - 证据引用

### 3. 创建的文件结构

```
backend/app/models/
├── __init__.py          # 统合导出8个模型
├── repo.py               # 仓库
├── upload_file.py        # 上传文件
├── raw_message.py        # 原始消息
├── commit.py             # 会话提交
├── snapshot.py           # 状态快照
├── branch.py             # 分支
├── branch_message.py     # 分支消息
└── diff_report.py        # 差异报告

backend/app/db/
├── __init__.py           # Base 导出
├── base.py               # DeclarativeBase 定义
└── session.py            # Engine + Session
```

### 4. 数据库连接配置

```yaml
Database:    PostgreSQL (pgvector-db2 Docker)
Host:        127.0.0.1
Port:        5433
Database:    chatbranch
Username:    postgres
Password:    251399
SQLAlchemy:  2.x
Driver:      psycopg2
```

### 5. 验证结果

```python
✅ from app.db.session import engine          # OK
✅ from app.db.base import Base              # OK
✅ from app.models import Repo, RawMessage   # OK
✅ Base.metadata.create_all(bind=engine)      # OK
✅ 8 tables created in PostgreSQL             # OK
```

### 6. 数据库表实际状态

```bash
$ docker exec -i pgvector-db2 psql -U postgres -d chatbranch -c "\dt"
              List of relations
 Schema |       Name        | Type  |  Owner
--------+-------------------+-------+----------
 public | branch_messages   | table | postgres
 public | branches          | table | postgres
 public | commits           | table | postgres
 public | diff_reports      | table | postgres
 public | raw_messages      | table | postgres
 public | repos             | table | postgres
 public | snapshots         | table | postgres
 public | upload_files      | table | postgres
(8 rows)
```

### 7. 外键关系图

```
repos
├── upload_files     (1:m, CASCADE)
├── raw_messages     (1:m, CASCADE)
├── commits          (1:m, CASCADE)
│   └── snapshots    (1:1, CASCADE)
│       └── branches (1:m, RESTRICT via base_snapshot_id)
│           ├── branch_messages (1:m, CASCADE)
│           └── diff_reports    (1:1, CASCADE)
└── diff_reports     (1:m, CASCADE)
```

### 8. 技术要点

**SQLAlchemy 2.0 新特性**：
- Mapped types (`Mapped[uuid.UUID]`, `Mapped[datetime]`, etc.)
- Type hints for columns
- `mapped_column()` API

**PostgreSQL 特有功能**：
- UUID 主键
- JSONB 字段存储动态数据
- 复合索引优化查询

## 待办事项

Phase 3 需要完成：
- Pydantic Schema（API 请求/响应模型）
- Import API 路由 (`POST /api/imports`)
- 文件上传服务
- 聊天记录解析器（WeFlow JSON 格式）
- 原始消息批量写入

## 下一步

**Phase 3: 导入链路**
1. 创建 Pydantic Schemas
2. 实现文件上传 API
3. 实现 WeFlow JSON 解析器
4. 批量写入 raw_messages
5. 触发 segmentation pipeline（Phase 4）

---
✅ Phase 2 完成于 2025-04-21
