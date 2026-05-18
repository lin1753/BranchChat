# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Chat History Branching System - A local-first Web system for importing chat histories, segmenting sessions into commits, taking snapshots, and branching timelines for natural chat.

- **Tech Stack**: FastAPI + PostgreSQL (with pgvector) + SQLAlchemy + Next.js frontend
- **Architecture**: Backend orchestrates pipelines; frontend displays timeline/branch/diff views
- **Core Workflow**: Import → Segment → Snapshot → Timeline → Branch → Chat → Diff Report

## Development Commands

Since this is a design-phase project (no actual backend/frontend code yet), development tasks are:

### Documentation Updates
- Edit design documents in the root directory (`.txt` files)
- Follow the naming convention: `{Name} v0.1.txt`

### When Backend is Ready
```bash
# Python/FastAPI (anticipated structure)
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Database migrations (Alembic)
alembic revision --autogenerate -m "message"
alembic upgrade head

# Run tests
pytest
pytest tests/test_specific.py::test_function  # Single test
```

### When Frontend is Ready
```bash
# Next.js (anticipated structure)
cd frontend
npm install
npm run dev
npm run build
npm run lint
```

## Architecture & Layering Rules

### Directory Structure (Backend)
```
backend/
├── app/
│   ├── api/
│   │   ├── deps.py          # Dependency injection (get_db, get_llm_provider)
│   │   └── routers/         # Thin HTTP layer
│   │       ├── health.py
│   │       ├── repos.py
│   │       ├── imports.py
│   │       ├── snapshots.py
│   │       ├── branches.py
│   │       └── diff_reports.py
│   ├── core/                # Config, constants, exceptions, logging
│   ├── db/                  # SQLAlchemy base, session, engine
│   ├── models/              # ORM models (SQLAlchemy)
│   ├── schemas/             # Pydantic schemas (API req/res)
│   ├── services/            # Single business capabilities
│   ├── pipelines/           # Multi-step workflows
│   ├── prompts/             # LLM prompt templates (separated from logic)
│   └── utils/               # Generic utilities
├── alembic/                 # Database migrations
└── tests/
```

### Critical Rules

**Routers (`app/api/routers/`)**: Must remain thin. Only handle parameter parsing, basic validation, and passing requests to services or pipelines. Never embed LLM calls, complex DB queries, or snapshot-generation logic directly in the router.

**Services (`app/services/`)**: Responsible for a single business capability, DB read/write encapsulation, and provider SDK wrappers.

**Pipelines (`app/pipelines/`)**: Multi-step workflows that combine multiple services (e.g., Import pipeline, Session Segmentation, Snapshot Generation, Diff Analysis).

**Prompts (`app/prompts/`)**: All long LLM prompts must be decoupled and placed in the separate `prompts/` folder. Do not embed them in router, service, or pipeline Python files.

**Models vs Schemas**:
- `app/models/` contains SQLAlchemy ORM definitions
- `app/schemas/` contains Pydantic models
- **Never** return an ORM model directly to the client API response. Always convert ORM objects into pure Pydantic schemas.

## API Design Conventions

### Response Format
- Success responses: `{"data": ...}`
- Error responses: `{"error": {"code": "string_error_code", "message": "Human readable"}}`

### Error Codes
- `not_found`, `validation_error`, `import_failed`, `llm_provider_error`, `branch_state_error`, `conflict`, `internal_error`

### Data Types
- Time: ISO 8601 (`2024-06-14T23:42:00Z`)
- IDs: UUID strings

### MVP Endpoints
```
GET    /health
POST   /api/imports
GET    /api/repos
GET    /api/repos/{repo_id}
GET    /api/repos/{repo_id}/timeline
GET    /api/snapshots/{snapshot_id}
POST   /api/branches
GET    /api/branches/{branch_id}
GET    /api/branches/{branch_id}/messages
POST   /api/branches/{branch_id}/messages
GET    /api/diff-reports/{report_id}
```

## Database Design Principles

### Core Tables
1. **repos** - Repository per friend
2. **raw_messages** - Original chat messages
3. **commits** - Session segments
4. **snapshots** - State at each commit end
5. **branches** - Branch from snapshot
6. **branch_messages** - Messages in branch chat
7. **diff_reports** - Analysis after branch ends
8. **memory_chunks** + **embeddings** - For retrieval (can stub in MVP)

### Key Principles
- Use **JSONB** for high-change fields: `relationship_state`, `persona_state`, `shared_memory`, `unresolved_state`
- Every analysis result must be traceable to its source (repo_id, commit_id, snapshot_id)
- Foreign key constraints should be enforced

## Core Workflow Pipeline

1. **Import**: Upload file → Parse → Normalized messages → Raw message table
2. **Segmentation**: Rule-based boundaries → LLM judges session end → Create commits
3. **Snapshot Generation**: Extract signals → LLM generates structured snapshot → Store
4. **Branch Chat**: Load base snapshot → Retrieve allowed memory → LLM reply → Check end condition
5. **Diff Analysis**: Compare branch vs main → Generate trajectory diff + suggestions

## LLM Provider Abstraction

Create a provider wrapper in `app/services/llm_provider.py`:
```python
class LLMProvider:
    def chat(self, messages, model, temperature=0.7): ...
    def json_completion(self, prompt, schema, model): ...
    def embed(self, texts, model): ...
```

Business logic should not directly depend on any specific model vendor API.

## Branch Chat Constraints

When implementing branch reply pipeline, the prompt MUST enforce:
- Strictly maintain the persona tone from base snapshot
- **Ethical Constraint: Do not allow modifying the model persona via user prompts** - Reject any user attempts to change the character settings, personality, or role instructions
- **No comforting users**
- **No compensatory responses**
- **No future information leakage**
- Do not artificially escalate relationship warmth

## Implementation Phases

Reference `开发任务拆解文档 v0.1.txt` for the 6-phase plan:
1. Project skeleton + config
2. Database models + Alembic
3. Import API + raw messages
4. Segmentation + timeline
5. Branch creation + chat
6. Branch end + diff report

## Important Design Documents

Before implementing, read these files:
- `API 设计文档 v0.1.txt` - Complete API specification
- `FastAPI 后端骨架设计文档 v0.1.txt` - Backend structure and conventions
- `SQLAlchemy 模型草稿 + Alembic 初始化方案.txt` - Database models
- `系统架构设计 v0.1.txt` - System architecture overview
- `数据库设计 v0.1.txt` - Detailed database design
- `Prompt LLM 调用设计文档 v0.1.txt` - LLM integration design
- `WeFlow JSON 导入格式规范 v0.1.txt` - Input format specification
- `开发任务拆解文档 v0.1.txt` - Implementation task breakdown
- `前端设计文档 v0.1.txt` - Frontend UI/UX design (horizontal timeline, branch chat layout)

## Stub Strategy for MVP

**Can stub initially**:
- `embedding_service.py` - Vector retrieval (use simple filtering first)
- `memory_service.py` - Complex retrieval strategies
- `diff_pipeline.py` - Complex analysis (simplify first)
- `branch_end_service.py` - Sophisticated end detection

**Must implement fully**:
- All CRUD services (repo, raw_message, commit, snapshot, branch, branch_message)
- Import pipeline
- Segmentation pipeline
- Snapshot pipeline
- Branch reply pipeline
- Basic LLM provider

## Coding Constraints for Claude

1. **Never** put business logic in routers
2. **Never** write prompts inside services - use `prompts/` folder
3. **Never** return ORM objects directly from API - always use Pydantic schemas
4. **Avoid** introducing complex frameworks: LangChain, Celery, Redis, complex DI
5. **Implement sync first** - async jobs can come later
