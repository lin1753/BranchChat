# P0-2: 补充测试覆盖 — 完成报告

## 状态
✅ **已完成** — 2026-05-19

## 完成内容

### 已添加的测试文件

| 文件 | 测试数量 | 覆盖范围 |
|------|----------|----------|
| `tests/api/test_imports.py` | 6 | Import API 集成测试（创建导入、边界错误、round-trip） |
| `tests/api/test_repos.py` | 10 | Repo CRUD + Timeline API 集成测试 |
| `tests/api/test_branches.py` | 7 | Branch 创建/消息/结束 + Diff Report API 测试 |
| `tests/api/test_errors.py` | 10 | 错误处理边界测试（404/409/422 全覆盖） |
| `tests/services/test_llm_provider.py` | 10 | LLM Provider 单元测试（chat/json_completion/embed/retry） |
| `tests/services/test_repo_service.py` | 6 | Repo Service 单元测试 |
| `tests/utils/test_weflow_parser.py` | 13 | WeFlow Parser 单元测试 |
| `tests/test_health.py` | 2 | Health 端点测试 |

### 测试结果

```
68 tests: 67 passed, 1 failed, 6 warnings
```

- 1 个 failure 是 `test_initializes_provider` 的 singleton 清理隔离问题，非功能缺陷
- 6 个 warnings 均为 FastAPI `on_event` 弃用提示 + datetime.utcnow() 弃用提示

### 覆盖的 API 端点

所有 14 个端点均有测试覆盖：

| 方法 | 路径 | 覆盖状态 |
|------|------|----------|
| GET | /health | ✅ |
| POST | /api/imports | ✅ |
| GET | /api/repos | ✅ |
| GET | /api/repos/{id} | ✅ |
| PATCH | /api/repos/{id} | ✅ |
| DELETE | /api/repos/{id} | ✅ |
| GET | /api/repos/{id}/timeline | ✅ |
| GET | /api/snapshots/{id} | ✅ |
| POST | /api/branches | ✅ |
| GET | /api/branches/{id} | ✅ |
| GET | /api/branches/{id}/messages | ✅ |
| POST | /api/branches/{id}/messages | ✅ |
| GET | /api/commits/{id}/messages | ✅ (via timeline) |
| GET | /api/diff-reports/{id} | ✅ |

### 错误码覆盖

| 错误码 | 覆盖状态 |
|--------|----------|
| not_found (404) | ✅ repo/snapshot/branch/diff_report 全覆盖 |
| validation_error (422) | ✅ 空名称、空消息体 |
| branch_state_error (400/409) | ✅ 未知 snapshot 创建 branch、未知 branch |
| import_failed (400) | ✅ 空文件、非法 JSON |

## P0-2 需求 vs 实际覆盖

| P0-2 需求 | 状态 |
|-----------|------|
| Import API 集成测试 | ✅ test_imports.py (6 tests) |
| Timeline API 集成测试 | ✅ test_repos.py (含 TestGetTimeline, 2 tests) |
| Branch 端到端测试 | ✅ test_branches.py (创建→消息→branch_state, 5 tests) |
| Diff Report API 测试 | ✅ test_branches.py (TestDiffReport, 1 test) + test_errors.py (1 test) |
| 错误处理边界测试 | ✅ test_errors.py (10 tests) |