# Phase 9 完成报告 - 前端 ↔ 后端 API 对接

## 状态
⚠️ **部分完成** — P9.1-P9.4 核心路由完成，缺导入/管理/数据完善

## 交付内容

### P9.1 — API Client 封装 ✅

| 文件 | 内容 |
|------|------|
| `lib/api.ts` | fetch wrapper + 统一 error handling + 14 个端点全覆盖 |

**关键设计**:
- `request<T>()` 泛型 helper — 自动 `Content-Type: application/json`，错误时 throw `ApiError(code, message)`
- 环境变量 `NEXT_PUBLIC_API_BASE_URL` 指向后端 (默认 `http://localhost:8000`)
- 所有响应类型完整定义：`RepoListItem`, `RepoDetail`, `TimelineItem`, `BranchResponseData`, `BranchMessageItem`, `BranchMessageResponse` 等
- API 函数：`listRepos`, `getRepo`, `getRepoTimeline`, `renameRepo`, `deleteRepo`, `createBranch`, `getBranch`, `getBranchMessages`, `sendBranchMessage`

### P9.2 — 数据流对接 ✅

| 页面 | 数据流 |
|------|--------|
| `/` (page.tsx) | mount → `listRepos()` → render repo list |
| `/repo/[repoId]` (repo/[repoId]/page.tsx) | mount → `getRepo()` + `getRepoTimeline()` → render timeline |
| Branch 创建 | 点击 node → `POST /api/branches` → 拉取 messages |
| Branch 消息 | 点击 topic → 显示消息; 发送 → `POST .../messages` → 显示 agent 回复 |

**repo/[repoId] 页数据流**:
```
init() {
  Promise.all([getRepo(id), getRepoTimeline(id)])
    → timelineToMainNodes()
    → setMainNodes() + setRepoInfo()
}
handleMainNodeClick() {
  createBranch(repoId, snapshotId)
    → getBranchMessages(branchId)
    → setBranchTopics()
}
handleSendMessage() {
  sendBranchMessage(branchId, text)
    → setChatMessages(append agent reply)
}
```

### P9.3 — Loading / Error 状态 ✅

两个页面均实现三态覆盖：

| 状态 | `/` (主页) | `/repo/[repoId]` |
|------|-----------|-------------------|
| Loading | `LoadingOverlay` + spinner | `StatusOverlay("loading")` |
| Error | `ErrorOverlay` + retry | `StatusOverlay("error")` + toast |
| Empty | `EmptyOverlay` | `StatusOverlay("empty")` |
| Success | `repo-grid` cards | timeline + branch |

### P9.4 — 多 Repo 路由 ✅

**路由结构**:
```
/                       → page.tsx          (repo 列表，接 API)
/repo/[repoId]          → repo/[repoId]/page.tsx  (timeline + branch + chat)
```

**已验证**:
- `/` SSR 渲染 `.repo-list-page` + loading spinner
- `/repo/[repoId]` SSR 渲染 TopSummary + 12 timeline nodes + branch-stage
- `← 返回仓库列表` 链接正常工作
- TypeScript `tsc --noEmit` 零错误
- Next.js build 零错误
- 后端 14 个端点全部可用

**CSS 样式**:
- `.repo-list-page`, `.repo-grid`, `.repo-card` 等完整样式
- `.repo-back-link` 返回链接样式
- `.repo-spinner`, `.repo-list-error`, `.repo-list-empty` 等 overlay 样式

---

## 已知缺陷

### 1. Repo 详情页 mock fallback 问题

`repo/[repoId]/page.tsx` 仍然 import `mockRepo`, `mockMainNodes`, `mockBranchTopics`:

- **初始状态**: `useState(mockRepo)`, `useState(mockMainNodes)`, `useState(mockBranchTopics)` — 页面首次渲染会用 mock 数据
- **API 失败时**: 仅设置 `pageStatus("error")`，但 mainNodes 仍为 mock 数据；关闭 overlay 后用户看到的是 mock 数据而非空状态
- **handleReset 时**: 直接 `setBranchTopics(mockBranchTopics)` 而没有重新 fetch

### 2. 缺少导入页面

`POST /api/imports` 接口已存在但前端没有导入 UI。用户无法从前端导入新的聊天记录。

### 3. 缺少仓库管理功能

API 中存在 `renameRepo()` 和 `deleteRepo()` 函数，但未暴露到 UI：
- 主页 repo 卡片只有点击跳转，没有重命名/删除按钮
- 详情页没有删除此 repo 的功能

### 4. Repo 详情页 stats 不准确

`messageCount` 硬编码为 0, `branchCount` 硬编码为 0 — 后端 `/api/repos/{id}` 返回的 `stats` 字段未被使用：
```json
"stats": {"message_count": 8, "commit_count": 2, "snapshot_count": 2, "branch_count": 7}
```

### 5. repo 名称编码问题

后端返回的部分 repo 名称出现乱码（如 `Ðì½õÁú` 应为 `徐锦龙`），这是后端数据库编码的历史遗留问题。

---

## 文件清单 (16 个源文件)

```
frontend/src/
├── app/
│   ├── globals.css                     # CSS 变量 + repo-list 样式 + timeline 样式
│   ├── layout.tsx                      # RootLayout (zh-CN)
│   ├── page.tsx                        # 主页 — repo 列表 (API)
│   └── repo/[repoId]/page.tsx         # Repo 详情 — timeline + branch + chat (API + mock fallback)
├── components/
│   ├── TopSummary.tsx
│   ├── MainTimeline.tsx
│   ├── MainNode.tsx
│   ├── BranchTimeline.tsx
│   ├── BranchTopic.tsx
│   ├── ChatMessage.tsx
│   └── ChatPanel.tsx                   # 备用，未使用
├── hooks/
│   ├── useMainTimelineScroll.ts
│   └── useBranchTimelineScroll.ts
├── lib/
│   └── api.ts                          # 14 API 函数
├── types/
│   └── index.ts                        # MainNode, BranchTopic, Message, RepoInfo, ViewMode
└── data/
    └── mock.ts                         # Mock 数据 (API 失败 fallback)
```

---

## P9 各子阶段状态

| 子阶段 | 状态 | 说明 |
|--------|------|------|
| P9.1 — API Client 封装 | ✅ | lib/api.ts 完整 |
| P9.2 — 数据流对接 | ⚠️ | 主页完全接入；详情页有 API 但初始状态用 mock |
| P9.3 — Loading/Error 状态 | ✅ | 三态覆盖 |
| P9.4 — 多 Repo 路由 | ✅ | `/ → /repo/[repoId]` 路由就绪 |

---

## 下一步 (Phase 10 建议)

P9 核心路由已完成，后续应聚焦 UI 完善和功能补全：

1. **导入页面** — 新建 `/import` 路由，文件上传 + 调用 `POST /api/imports`
2. **Repo 管理** — 主页卡片加删除/重命名按钮；详情页加删除入口
3. **清理 mock 依赖** — `repo/[repoId]` 页移除 mock 初始值，API 失败时真正 fallback 到 empty
4. **修复 stats 数据** — RepoInfo 使用后端 `stats` 字段填充 messageCount/branchCount

---

⚡ Phase 9 核心功能完成于 2026-05-14