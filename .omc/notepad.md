# Notepad
<!-- Auto-managed by OMC. Manual edits preserved in MANUAL section. -->

## Priority Context
<!-- ALWAYS loaded. Keep under 500 chars. Critical discoveries only. -->
ChatBranch: WeChat history branching system. Backend done (Phases 1-6). Frontend not started. Recent fixes: snapshot_count=0, NUL chars, multi-reply, file dedup, WeFlow cleaner. Pending: SSE streaming, branch granularity, frontend, stability.

## Working Memory
<!-- Session notes. Auto-pruned after 7 days. -->
### 2026-04-26 10:39
ChatBranch 任务计划 (2026-04-26):
P0-后端稳定性: 1)MVP验收测试 2)end_branch参数修复(已完成待验证) 3)API响应码统一
P1-用户待办: 4)SSE流式反馈 5)Branch粒度细化(消息级分支)
P2-前端: 6)Next.js前端开发(Timeline/BranchChat/DiffReport)
P3-进阶: 7)向量检索pgvector 8)Prompt调优 9)用户系统
当前: Branch Chat模型切换到deepseek-v4-flash(英伟达API)
### 2026-05-14 01:32
### 2026-05-14
Frontend Phase 1 done, port 3001. Fixes applied to match interactive-preview.html:
- branch-cross-meta moved OUTSIDE branch-stage (sibling) so it animates independently
- MainTimeline now repositions nodes on branch-open: anchor→260px, futures shift accordingly, history fade
- BranchTimeline uses dynamic scroll-based above/below cross detection
- Toolbar added (reset + open branch buttons)
- --line-center-y scoped to .timeline-stage
ChatPanel still needs: move INSIDE branch-stage so it fades in/out with branch animation. Currently outside.


## 2026-04-26 10:39
ChatBranch 任务计划 (2026-04-26):
P0-后端稳定性: 1)MVP验收测试 2)end_branch参数修复(已完成待验证) 3)API响应码统一
P1-用户待办: 4)SSE流式反馈 5)Branch粒度细化(消息级分支)
P2-前端: 6)Next.js前端开发(Timeline/BranchChat/DiffReport)
P3-进阶: 7)向量检索pgvector 8)Prompt调优 9)用户系统
当前: Branch Chat模型切换到deepseek-v4-flash(英伟达API)


## MANUAL
<!-- User content. Never auto-pruned. -->

