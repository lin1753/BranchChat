# Chat History Branching System - AI Agent Instructions

This project is a local-first Web system for importing chat histories, segmenting sessions into commits, taking snapshots, and branching timelines for natural chat, built primarily with **FastAPI**, **PostgreSQL** (with **pgvector**), and **SQLAlchemy**.

## 🏗️ Architecture & Layering Rules

- **Routers (`app/api/routers/`)**: Must remain thin. They only handle parameter parsing, basic validation, and passing requests to services or pipelines. Never embed LLM calls, complex DB queries, or snapshot-generation logic directly in the router.
- **Services (`app/services/`)**: Responsible for a single business capability, DB read/write encapsulation, and provider SDK wrappers.
- **Pipelines (`app/pipelines/`)**: Multi-step workflows that combine multiple services (e.g., Import pipeline, Session Segmentation, Snapshot Generation, Diff Analysis).
- **Prompt Management (`app/prompts/`)**: All long LLM prompts must be decoupled and placed in the separate `prompts/` folder. Do not embed them in router, service, or pipeline python files.
- **Models vs. Schemas**: 
  - `app/models/` contains SQLAlchemy ORM definitions.
  - `app/schemas/` contains Pydantic models. 
  - **Never** return an ORM model directly to the client API response. Always convert ORM objects into pure Pydantic schemas.

## 🔌 API Design Conventions

- **RESTful Resources**: Focus on core resources like `repo`, `import`, `snapshot`, `branch`, and `diff_report`.
- **Response Format**:
  - Success responses must be wrapped in a `data` key: `{"data": ...}`
  - Error responses must follow:
    ```json
    {
      "error": {
        "code": "string_error_code",  // e.g. "not_found", "validation_error", "import_failed"
        "message": "Human readable message"
      }
    }
    ```
- **Data Types**:
  - Time format: `ISO 8601` (`2024-06-14T23:42:00Z`)
  - ID format: `UUID` string (`6b0f3d4a-4d2e-4d8a-b5d2-9f0f2a4d1e77`)

## 🔄 Core MVP Workflow

Always align implementation with the core workflow pipeline:
1. Import Chat History 
2. Generate Raw Messages 
3. Segment into Commits (Rule + LLM hybrid approach) 
4. Generate Snapshots
5. Browse Timeline
6. Create Branch from Snapshot
7. Branch Chatting
8. End Branch & Generate Diff Report

## 📚 References to Existing Design Documents

Please cross-reference the detailed root text files for specific system designs before generating new code:
- [API 设计文档 v0.1.txt](<API 设计文档 v0.1.txt>)
- [FastAPI 后端骨架设计文档 v0.1.txt](<FastAPI 后端骨架设计文档 v0.1.txt>)
- [SQLAlchemy 模型草稿 + Alembic 初始化方案.txt](<SQLAlchemy 模型草稿 + Alembic 初始化方案.txt>)
- [系统架构设计 v0.1.txt](<系统架构设计 v0.1.txt>)
- [数据库设计 v0.1.txt](<数据库设计 v0.1.txt>)
- [Prompt LLM 调用设计文档 v0.1.txt](<Prompt  LLM 调用设计文档 v0.1.txt>)
