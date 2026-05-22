"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { ViewMode, Message, MainNode, BranchTopic, RepoInfo } from "@/types";
import {
  getRepoTimeline,
  createBranch,
  getCommitTopics,
  sendBranchMessage,
  streamBranchMessage,
  deleteRepo,
  TimelineItem,
  TopicGroup,
  ApiError,
  getRepo,
} from "@/lib/api";
import TopSummary from "@/components/TopSummary";
import MainTimeline from "@/components/MainTimeline";
import BranchTimeline from "@/components/BranchTimeline";
import Link from "next/link";

// ── Helpers ──

const NODE_GAP_X = 180;

function timelineToMainNodes(timeline: TimelineItem[], repoId: string): MainNode[] {
  return timeline.map((item, idx) => ({
    id: item.commit_id,
    date: formatDate(item.timestamp_start),
    title: item.title,
    x: 120 + idx * NODE_GAP_X,
    isAnchor: true,
    snapshotId: item.snapshot_id,
    repoId,
  }));
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  return `${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()}`;
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  const h = d.getHours();
  const m = d.getMinutes().toString().padStart(2, "0");
  const period = h < 12 ? "上午" : h < 18 ? "下午" : "晚上";
  const h12 = h === 0 ? 12 : h > 12 ? h - 12 : h;
  return `${period} ${h12}:${m}`;
}

function topicsToBranchTopics(
  topics: TopicGroup[],
  startY: number,
): BranchTopic[] {
  const result: BranchTopic[] = [];
  let y = startY;
  for (const topic of topics) {
    const topicId = `topic-${topic.title}`;
    const messages: Message[] = topic.messages.map((m) => ({
      id: m.id,
      role: m.sender_role === "friend" ? ("friend" as const) : ("user" as const),
      text: m.message_text,
    }));
    result.push({
      id: topicId,
      branchId: "",
      time: topic.title,
      y,
      summary: topic.summary,
      messages,
    });
    y += 120;
  }
  return result;
}

// ── Empty fallback (no mock) ──

const EMPTY_REPO: RepoInfo = {
  name: "",
  subtitle: "",
  messageCount: 0,
  sessionCount: 0,
  branchCount: 0,
};

// ── Status components ──

function StatusOverlay({ state, onDismiss }: { state: "loading" | "error" | "empty" | null; onDismiss?: () => void }) {
  if (!state) return null;
  return (
    <div className="status-overlay">
      {state === "loading" && (
        <div className="status-content">
          <div className="status-spinner" />
          <div className="status-text">正在加载时间线...</div>
        </div>
      )}
      {state === "error" && (
        <div className="status-content">
          <div className="status-icon error">!</div>
          <div className="status-text">加载失败，请检查网络连接后刷新</div>
          {onDismiss && (
            <button className="repo-error-retry" onClick={onDismiss}>
              关闭
            </button>
          )}
        </div>
      )}
      {state === "empty" && (
        <div className="status-content">
          <div className="status-icon empty">0</div>
          <div className="status-text">该仓库暂无时间线数据</div>
        </div>
      )}
    </div>
  );
}

function Toast({ message, type, onDismiss }: { message: string; type: "error" | "info"; onDismiss: () => void }) {
  useEffect(() => {
    const t = setTimeout(onDismiss, 4000);
    return () => clearTimeout(t);
  }, [onDismiss]);

  return (
    <div className={`toast toast-${type}`}>
      <span>{message}</span>
      <button onClick={onDismiss}>×</button>
    </div>
  );
}

// ── Page ──

export default function RepoPage() {
  const params = useParams();
  const router = useRouter();
  const repoId = params.repoId as string;

  const [mode, setMode] = useState<ViewMode>("main-only");
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [activeTopicId, setActiveTopicId] = useState<string | null>(null);
  const [chatMessages, setChatMessages] = useState<Message[]>([]);

  // No mock initial values — start empty, populated by init()
  const [repoInfo, setRepoInfo] = useState<RepoInfo>(EMPTY_REPO);
  const [mainNodes, setMainNodes] = useState<MainNode[]>([]);
  const [branchTopics, setBranchTopics] = useState<BranchTopic[]>([]);
  const [currentBranchId, setCurrentBranchId] = useState<string | null>(null);

  const [pageStatus, setPageStatus] = useState<"loading" | "error" | "empty" | null>("loading");
  const [branchLoading, setBranchLoading] = useState(false);
  const [sendLoading, setSendLoading] = useState(false);
  const [toast, setToast] = useState<{ message: string; type: "error" | "info" } | null>(null);

  const initCalledRef = useRef(false);

  // ── Init ──
  const doInit = useCallback(async () => {
    setPageStatus("loading");
    try {
      const [repoDetail, timelineData] = await Promise.all([
        getRepo(repoId),
        getRepoTimeline(repoId),
      ]);
      console.log("[doInit] repoDetail:", repoDetail);
      console.log("[doInit] stats:", repoDetail.stats);
      console.log("[doInit] timelineData:", timelineData);
      const nodes = timelineToMainNodes(timelineData.timeline, repoId);
      console.log("[doInit] mainNodes:", nodes.length, nodes);
      if (nodes.length === 0) {
        console.warn("[doInit] No timeline nodes — will show empty state");
        setMainNodes([]);
        setRepoInfo({ ...EMPTY_REPO, name: repoDetail.friend_name || repoDetail.name });
        setPageStatus("empty");
        return;
      }
      const info: RepoInfo = {
        name: repoDetail.friend_name || repoDetail.name,
        subtitle: `${repoDetail.name}聊天记录`,
        messageCount: (repoDetail.stats as any)?.message_count ?? 0,
        sessionCount: nodes.length,
        branchCount: (repoDetail.stats as any)?.branch_count ?? 0,
      };
      setRepoInfo(info);
      setMainNodes(nodes);
      setPageStatus(null);
    } catch (err) {
      console.warn("API unavailable for repo page:", err);
      setMainNodes([]);
      setRepoInfo(EMPTY_REPO);
      setPageStatus("error");
    }
  }, [repoId]);

  useEffect(() => {
    if (initCalledRef.current) return;
    initCalledRef.current = true;
    doInit();
  }, [doInit]);

  // Scroll
  const anchorNodeId = mainNodes.length > 0 ? mainNodes[0].id : "";
  const effectiveAnchorId = selectedNodeId || anchorNodeId;
  useEffect(() => {
    if (!effectiveAnchorId) return;
    const anchor = mainNodes.find((n) => n.id === effectiveAnchorId);
    if (anchor) {
      const vp = document.querySelector(".timeline-viewport");
      if (vp) vp.scrollLeft = anchor.x - 300;
    }
  }, [mainNodes, effectiveAnchorId]);

  // ── Handlers ──
  const handleMainNodeClick = useCallback(
    async (nodeId: string) => {
      const node = mainNodes.find((n) => n.id === nodeId);
      if (!node) return;
      if (mode === "branch-open") {
        setMode("main-only");
        setSelectedNodeId(null);
        setActiveTopicId(null);
        setChatMessages([]);
        setBranchTopics([]);
        setCurrentBranchId(null);
        return;
      }
      setMode("branch-open");
      setSelectedNodeId(nodeId);
      setActiveTopicId(null);
      setChatMessages([]);
      setBranchLoading(true);
      try {
        // Load topic groups from commit messages (LLM-segmented)
        const topicData = await getCommitTopics(nodeId);
        console.log("[handleMainNodeClick] commitTopics for", nodeId, ":", topicData);
        if (topicData.topics && topicData.topics.length > 0) {
          setBranchTopics(topicsToBranchTopics(topicData.topics, 100));
          console.log("[handleMainNodeClick] branchTopics set:", topicData.topics.length, "topics");
        } else {
          console.warn("[handleMainNodeClick] No topics returned for commit", nodeId);
        }
      } catch (err) {
        const msg = err instanceof ApiError ? err.message : "加载消息失败";
        setToast({ message: msg, type: "error" });
      }
      setBranchLoading(false);
    },
    [mode, mainNodes],
  );

  const handleTopicClick = useCallback(
    (topicId: string) => {
      const topic = branchTopics.find((t) => t.id === topicId);
      if (!topic) return;
      setActiveTopicId(topicId);
      setChatMessages([...topic.messages]);
    },
    [branchTopics],
  );

  const handleSendMessage = useCallback(
    async (text: string) => {
      const newMsg: Message = { id: `u${Date.now()}`, role: "user", text };
      setChatMessages((prev) => [...prev, newMsg]);

      const doStreamSend = async (branchId: string) => {
        setSendLoading(true);
        // Placeholder for streaming reply
        const placeholderId = `f${Date.now()}`;
        const placeholderMsg: Message = { id: placeholderId, role: "friend", text: "" };
        setChatMessages((prev) => [...prev, placeholderMsg]);

        try {
          for await (const event of streamBranchMessage(branchId, text)) {
            switch (event.type) {
              case "chunk":
                // Accumulate text chunks into placeholder
                setChatMessages((prev) =>
                  prev.map((m) =>
                    m.id === placeholderId
                      ? { ...m, text: m.text + (event.text || "") }
                      : m,
                  ),
                );
                break;
              case "reply_complete":
                // Replace placeholder with final message
                setChatMessages((prev) =>
                  prev.map((m) =>
                    m.id === placeholderId
                      ? {
                          id: event.id || placeholderId,
                          role: "friend" as const,
                          text: event.message_text || m.text,
                        }
                      : m,
                  ),
                );
                break;
              case "branch_state":
                if (event.ended) {
                  setToast({
                    message: `对话已结束: ${event.ending_summary || ""}`,
                    type: "info",
                  });
                }
                break;
              case "error":
                setToast({ message: event.message || "流式传输错误", type: "error" });
                break;
            }
          }
        } catch (err) {
          const msg = err instanceof ApiError ? err.message : "发送失败";
          setToast({ message: msg, type: "error" });
          // Remove placeholder on error
          setChatMessages((prev) => prev.filter((m) => m.id !== placeholderId));
        }
        setSendLoading(false);
      };

      if (!currentBranchId) {
        // Lazy-create branch on first message
        const node = mainNodes.find((n) => n.id === selectedNodeId);
        if (!node) return;
        const snapId = (node as any).snapshotId as string | undefined;
        const rId = (node as any).repoId as string | undefined;
        if (!snapId || !rId) return;
        setSendLoading(true);
        try {
          const branch = await createBranch(rId, snapId);
          setCurrentBranchId(branch.id);
          await doStreamSend(branch.id);
        } catch (err) {
          const msg = err instanceof ApiError ? err.message : "创建分支失败";
          setToast({ message: msg, type: "error" });
          setSendLoading(false);
          // Remove user message on failure
          setChatMessages((prev) => prev.filter((m) => m.id !== newMsg.id));
        }
        return;
      }

      await doStreamSend(currentBranchId);
    },
    [currentBranchId, mainNodes, selectedNodeId],
  );

  // Reset — re-fetch from API instead of falling back to mock
  const handleReset = useCallback(async () => {
    setMode("main-only");
    setSelectedNodeId(null);
    setActiveTopicId(null);
    setChatMessages([]);
    setBranchTopics([]);
    setCurrentBranchId(null);
    await doInit();
  }, [doInit]);

  const handleOpenBranch = useCallback(async () => {
    if (mainNodes.length === 0) return;
    handleMainNodeClick(mainNodes[mainNodes.length - 1].id);
  }, [mainNodes, handleMainNodeClick]);

  const activeTopic = activeTopicId ? branchTopics.find((t) => t.id === activeTopicId) ?? null : null;
  const anchorNode = mainNodes.find((n) => n.id === effectiveAnchorId);
  const anchorDate = anchorNode?.date ?? mainNodes[mainNodes.length - 1]?.date ?? "";

  // ── Delete repo ──
  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [deleteLoading, setDeleteLoading] = useState(false);

  const handleDeleteRepo = useCallback(async () => {
    setDeleteLoading(true);
    try {
      await deleteRepo(repoId);
      router.push("/");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "删除失败";
      setToast({ message: msg, type: "error" });
      setDeleteConfirm(false);
    }
    setDeleteLoading(false);
  }, [repoId, router]);

  return (
    <div className={`page ${mode === "branch-open" ? "branch-open-mode" : ""}`}>
      <TopSummary repo={repoInfo} />

      {/* Back link */}
      <Link href="/" className="repo-back-link">
        ← 返回仓库列表
      </Link>

      {/* Delete repo */}
      <button
        className="repo-delete-btn"
        onClick={() => setDeleteConfirm(true)}
        title="删除此仓库"
      >
        删除仓库
      </button>

      {/* Delete confirm dialog */}
      {deleteConfirm && (
        <div className="dialog-overlay" onClick={() => setDeleteConfirm(false)}>
          <div className="dialog-box" onClick={(e) => e.stopPropagation()}>
            <div className="dialog-title">删除仓库</div>
            <div className="dialog-msg">
              确定要删除「{repoInfo.name}」的聊天记录吗？此操作不可恢复。
            </div>
            <div className="dialog-actions">
              <button className="dialog-btn-cancel" onClick={() => setDeleteConfirm(false)}>
                取消
              </button>
              <button
                className="dialog-btn-danger"
                onClick={handleDeleteRepo}
                disabled={deleteLoading}
              >
                {deleteLoading ? "删除中..." : "确认"}
              </button>
            </div>
          </div>
        </div>
      )}

      <StatusOverlay
        state={pageStatus}
        onDismiss={() => setPageStatus(null)}
      />

      {toast && (
        <Toast message={toast.message} type={toast.type} onDismiss={() => setToast(null)} />
      )}

      {mainNodes.length > 0 && (
        <>
          <MainTimeline
            nodes={mainNodes}
            selectedNodeId={selectedNodeId}
            isBranchOpen={mode === "branch-open"}
            anchorNodeId={effectiveAnchorId}
            onNodeClick={handleMainNodeClick}
          />

          <div className="branch-cross-meta">
            <div className="branch-cross-date">{anchorDate}</div>
            <button className="branch-close-btn" onClick={() => handleMainNodeClick(selectedNodeId || "")}>
              ← 关闭分支
            </button>
          </div>

          <BranchTimeline
            topics={branchTopics}
            activeTopicId={activeTopicId}
            summary={activeTopic?.summary ?? null}
            messages={chatMessages}
            sendLoading={sendLoading}
            loading={branchLoading}
            onTopicClick={handleTopicClick}
            onSend={handleSendMessage}
          />
        </>
      )}
    </div>
  );
}