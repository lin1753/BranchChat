# Phase 8 完成报告 - 前端原型迁移 (Next.js + React + TypeScript)

## 状态
✅ **已完成** - 前端初稿迁移 (2026-05-14)

## 背景

将 `preview/` 目录下的纯 HTML/CSS/JS 交互原型忠实迁移到 Next.js 14 + React 18 + TypeScript 技术栈。使用本地 mock 数据驱动，不接后端 API。不做设计重做，只做组件化复刻。

## 迁移原则

1. 忠实迁移已确认正确的原型结构，不重做设计
2. main 线固定横线，节点左右流动
3. branch 线固定竖线，节点上下流动
4. branch 交点上方 topic 只有光球
5. branch 交点下方 topic 只显示时间，不显示摘要
6. 摘要只显示在右侧 chat 区域上方
7. chat 区固定，不跟随 branch 滚动
8. 只有点击 topic 点才切换 chat 内容
9. 使用本地 mock 数据，不接后端
10. 不引入 Redux/Zustand 等状态库，使用 useState

## 交付内容

### 目录结构

```
frontend/
├── package.json
├── tsconfig.json
├── next.config.js
├── tailwind.config.ts
├── postcss.config.js
└── src/
    ├── app/
    │   ├── globals.css          # CSS 变量 + 全局样式
    │   ├── layout.tsx           # RootLayout
    │   └── page.tsx             # 主页面 - 状态中心
    ├── components/
    │   ├── TopSummary.tsx       # 顶部摘要
    │   ├── MainTimeline.tsx     # 固定横线 + 可滚动节点轨道
    │   ├── MainNode.tsx         # 主时间线节点
    │   ├── BranchTimeline.tsx   # 固定竖线 + topic 轨道 + chat 面板
    │   ├── BranchTopic.tsx      # 分支 topic 节点
    │   ├── ChatMessage.tsx      # 单条消息气泡
    │   └── ChatPanel.tsx        # 聊天面板 (备用, 当前合并到 BranchTimeline)
    ├── hooks/
    │   ├── useMainTimelineScroll.ts  # 纵滚轮→横滚动 + 拖拽
    │   └── useBranchTimelineScroll.ts # 纵向滚轮
    ├── data/
    │   └── mock.ts             # Mock 数据 (12 主节点 + 8 branch topics)
    └── types/
        └── index.ts            # 类型定义
```

### 组件架构

```
page.tsx (useState 管理所有状态)
├── TopSummary              —— 固定顶部居中
├── preview-toolbar          —— 右上角切换按钮
├── MainTimeline             —— 固定横线 + overflow-x 容器
│   └── MainNode[]           —— 绝对定位，CSS transition 动画
├── branch-cross-meta        —— 交点日期大标题
└── BranchTimeline           —— 固定竖线 + branch-chat-fixed (同一容器)
    ├── BranchTopic[]         —— 动态 above/below 检测
    └── .branch-chat-fixed    —— 固定右侧, 包含 summary + chat
```

### 状态管理 (无状态库)

所有状态在 `page.tsx` 顶层用 `useState` 管理:

| 状态 | 类型 | 说明 |
|------|------|------|
| `mode` | `"main-only" \| "branch-open"` | 页面模式 |
| `selectedNodeId` | `string \| null` | 当前选中主节点 |
| `activeTopicId` | `string \| null` | 当前活跃 topic |
| `chatMessages` | `Message[]` | 当前 topic 消息 + 用户新发的 |

### 类型定义

```typescript
interface MainNode {
  id: string; date: string; title: string;
  x: number;        // 轨道像素位置
  isAnchor?: bool;  // 是否可开启 branch
}

interface BranchTopic {
  id: string; branchId: string;
  time: string;       // "上午 9:00"
  y: number;          // 轨道像素位置
  summary: string;
  messages: Message[];
}

interface Message {
  id: string;
  role: "friend" | "user";
  text: string;
}
```

### Mock 数据

| 数据 | 内容 |
|------|------|
| `mockRepo` | 徐锦龙, 8消息 5会话 3分支 |
| `mockMainNodes` | 12 个节点 (5个历史 + 1个锚点 + 6个未来) |
| `mockBranchTopics` | 8 个 topic (2个交点上方 + 6个下方, 含完整消息数据) |
| `BRANCH_CROSS_Y` | 180px |

### 动画与交互

| 行为 | 实现 |
|------|------|
| Main-only → Branch-open | `branch-open-mode` CSS class 触发 transitions |
| Timeline stage 上移 | `top: 300px` → `top: 180px` (600ms ease) |
| 主节点重新定位 | anchor → 260px, 未来节点平移偏移 |
| 历史节点淡出 | `hidden-history` class → `opacity: 0` |
| Branch stage 出现 | `opacity` + `translateY` (420ms/600ms ease) |
| Branch cross date 出现 | `opacity` + `translateY` (360ms/500ms ease) |
| Topic 穿越交点 | 动态 scroll-based 检测, `is-above-cross`/`is-below-cross` |
| 主时间线滚轮 | 纵滚轮转横滚 + 拖拽 (useMainTimelineScroll) |
| 分支滚轮 | 原生纵向滚轮 (useBranchTimelineScroll) |

## 与原型的对应关系

| 原型文件 | React 对应 |
|----------|-----------|
| `preview/style.css` | `src/app/globals.css` (CSS 变量 + 类名完全一致) |
| `preview/timeline-scroll.js` | `src/hooks/useMainTimelineScroll.ts` + `useBranchTimelineScroll.ts` |
| `preview/interactive-preview.html` | `src/app/page.tsx` + 全部 components |
| 内联 JS (topicData, activateTopic...) | React state + callbacks |

## 运行方式

```bash
cd frontend
npm install
npm run dev
# → http://localhost:3001
```

## 已知限制 (后续优化)

- ChatPanel 组件已创建但当前合并到 BranchTimeline 中，后续可提取
- Topic above/below 判断基于静态 y 坐标 + scrollTop，滚动时需重新计算
- 无响应式适配 (桌面优先)
- 无键盘/无障碍优化
- 无路由 (单页应用)

## 下一步

- Phase 9: 接入后端 API (替换 mock 数据)
- UI 精修: 动效打磨、视觉统一、响应式
- 多 branch 支持、branch 创建流程
- SSE 流式聊天集成

---

✅ Phase 8 完成于 2026-05-14