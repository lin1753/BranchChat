# Phase 10 开发任务 — 功能补全 (2026-05-14)

## 状态
✅ **已完成** — 2026-05-15

## 背景
Phase 9 完成了核心路由（P9.1-P9.4），但仍缺少导入页面、仓库管理、mock清理等功能。

## 任务列表

### P10.1 — 导入聊天页面 ✅
**状态**: ✅ 已完成

- [x] 新建 `app/import/page.tsx` — 文件拖拽/选取上传
- [x] 调用 `POST /api/imports` (multipart/form-data)
- [x] 表单字段: file (WeFlow JSON), repo_name, friend_name
- [x] 上传进度 + 成功/失败反馈
- [x] 导入成功后跳转到 `/repo/{repoId}`
- [x] 主页增加 "导入聊天" 入口按钮

**验证**:
- [x] tsc --noEmit 零错误
- [x] npm run build 零错误
- [x] 三个路由 (/, /import, /repo/[id]) 均返回 200
- [x] SSR HTML 验证通过 (repo-import-btn, import-page, import-dropzone)

### P10.2 — Repo 管理（重命名/删除） ✅
**状态**: ✅ 已完成

- [x] 主页 repo 卡片增加删除按钮 (×)
- [x] 删除确认 dialog → `deleteRepo(id)` + 乐观删除
- [x] 主页 repo 卡片增加重命名入口 (双击名称)
- [x] 行内编辑 → `renameRepo(id, newName)` + Enter保存/Escape取消/失焦保存
- [x] 详情页增加删除此 repo 入口（右上角"删除仓库"按钮）+ 确认 dialog

**验证**:
- [x] tsc --noEmit 零错误
- [x] npm run build 零错误
- [x] 三个路由 (/, /import, /repo/[id]) 均返回 200
- [x] SSR HTML 含 `repo-card-delete`, `repo-delete-btn`
- [x] CSS bundle 含 `dialog-overlay`, `dialog-box`, `dialog-btn-danger`

### P10.3 — 清理 mock 依赖 ✅
**状态**: ✅ 已完成

- [x] `repo/[repoId]/page.tsx` 移除 `import { mockRepo, mockMainNodes, mockBranchTopics }` 
- [x] `useState` 初始值改为 `[]` / `EMPTY_REPO`，无 mock 数据闪现
- [x] API 失败 → `setPageStatus("error")` + 清空数据，不 fallback 到 mock
- [x] `handleReset` 调用 `doInit()` 重新 fetch API，不回退 mock
- [x] 无数据时 toolbar/timeline/branch 全部隐藏 (`mainNodes.length > 0 && ...`)
- [x] SSR 输出零 mock 引用

**验证**:
- [x] tsc --noEmit 零错误
- [x] npm run build 零错误 (repo 页从 6.76kB 降到 4.79kB)
- [x] 三个路由 200
- [x] grep mock — 仅注释中保留，无实际引用

### P10.4 — 修复 stats 数据 ✅
**状态**: ✅ 已完成

- [x] `api.ts` 新增 `RepoStats` 接口，`RepoListItem.stats` 从 `Record<string, unknown>` 改为强类型
- [x] `repo/[repoId]` `doInit()` 中 `RepoInfo.messageCount` 从 `repoDetail.stats.message_count` 读取
- [x] `RepoInfo.branchCount` 从 `repoDetail.stats.branch_count` 读取
- [x] `sessionCount` 由 timeline nodes 长度确定（最可靠）
- [x] 详情页 TopSummary 显示真实 stats

**验证**:
- [x] tsc --noEmit 零错误
- [x] npm run build 零错误
- [x] TopSummary 使用 API stats 字段，不再硬编码 0

---

## 完成标准

所有 4 个子任务完成后 → 更新 `开发任务计划.md` 和 `docs/phase10-completion.md`

---

## 验证清单

| 验证项 | P10.1 | P10.2 | P10.3 | P10.4 |
|--------|-------|-------|-------|-------|
| tsc --noEmit 零错误 | ✅ | ✅ | ✅ | ✅ |
| npm run build 零错误 | ✅ | ✅ | ✅ | ✅ |
| 功能实测通过 | ✅ | ✅ | ✅ | ✅ |

---

## 完成标准

所有 4 个子任务完成后 → 更新 `开发任务计划.md` 和 `docs/phase10-completion.md`

---

*最后更新: 2026-05-14*

---

## Phase 10 优化 — 2026-05-16

### P10.5 — 去掉 toolbar 按钮 ✅
- [x] 移除 `preview-toolbar`（"重置到 Main Only" + "打开 Branch"）
- [x] 保留 `handleReset` 逻辑，点击锚点节点仍可打开分支

### P10.6 — 修复 Branch 加载状态 ✅
- [x] `BranchTimeline` 新增 `loading` prop
- [x] loading 结束后无数据显示"该节点暂无分支数据"空状态
- [x] `getBranchMessages` 独立错误处理

### P10.7 — 修复仓库管理（删除/重命名）✅
- [x] 重命名 `onChange` 接入 `setEditingName`（修复输入无响应）
- [x] 删除失败显示 error overlay（修复静默忽略）
- [x] 确认对话框增加 loading 状态 + 按钮禁用

### P10.8 — 首页美术设计 ✅
- [x] 首页简化为两个大卡片入口：导入聊天 / 仓库管理
- [x] CB Logo + 渐变装饰背景 + 描述文字
- [x] 仓库管理面板独立页面，带返回按钮
- [x] 卡片 hover 动效、阴影、颜色区分

### P10.9 — 修复 Branch Topic 数据来源 ✅
- [x] 新增 `GET /api/commits/{commit_id}/messages` 后端接口
- [x] 前端 `handleMainNodeClick` 改为从 commit raw_messages 加载 topic 点
- [x] Branch 延迟创建：仅在用户首次发送消息时才 `createBranch`
- [x] `handleSendMessage` 支持首次发送时自动创建 branch

### 验证清单

| 验证项 | P10.5 | P10.6 | P10.7 | P10.8 | P10.9 |
|--------|-------|-------|-------|-------|-------|
| tsc --noEmit 零错误 | ✅ | ✅ | ✅ | ✅ | ✅ |
| npm run build 零错误 | ✅ | ✅ | ✅ | ✅ | ✅ |
| 后端启动正常 | — | — | — | — | ✅ | ✅ |

### P10.10 — LLM 话题切分 + 关闭分支按钮

**问题**: Topic 点逐条展示太碎；Branch 打开后无法回到 Main Only

**方案**:
- A: 新增 `app/prompts/topic_segmenter.py` — LLM prompt 将 commit messages 切分成话题组
- B: 新增 `app/services/topic_service.py` — 调用 LLM json_completion 进行话题切分
- C: 改造 `GET /api/commits/{id}/messages?group_by=topic` 返回 topics 数组
- D: 前端调用 topic 接口 + 更新展示逻辑
- E: 添加"关闭分支"按钮回到 Main Only

| 步骤 | 状态 |
|------|------|
| A — topic_segmenter prompt | ✅ |
| B — topic_service | ✅ |
| C — commits API 改造 | ✅ |
| D — 前端适配 | ✅ |
| E — "关闭分支"按钮 | ✅ |

### P10.11 — 修复 Branch 过早结束 (409 Conflict) ✅

**问题**: 第一轮对话后 LLM 返回 `should_end=true`，branch 立即结束，后续消息返回 409

**修复**:
- `branch_reply_pipeline.py`: `should_end` 必须在 `MIN_MESSAGES_BEFORE_JUDGE`(12条) 后才生效，硬上限改为 `ABSOLUTE_MAX_MESSAGES`(40条)
- `branch_reply.py` prompt: 强化结束判断规则 — "单条消息回复后永远不要结束，至少4-6轮对话后才考虑"

### 验证清单

| 验证项 | P10.5 | P10.6 | P10.7 | P10.8 | P10.9 | P10.10 | P10.11 |
|--------|-------|-------|-------|-------|-------|--------|--------|
| tsc --noEmit 零错误 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| npm run build 零错误 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | — |
| 后端启动正常 | — | — | — | — | ✅ | ✅ | ✅ |