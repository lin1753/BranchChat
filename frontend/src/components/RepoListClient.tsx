"use client";

import { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { RepoListItem, renameRepo, deleteRepo, ApiError } from "@/lib/api";

/* ── Confirm Dialog ── */

function ConfirmDialog({
  title,
  message,
  onConfirm,
  onCancel,
  loading,
}: {
  title: string;
  message: string;
  onConfirm: () => void;
  onCancel: () => void;
  loading?: boolean;
}) {
  return (
    <div className="dialog-overlay" onClick={onCancel}>
      <div className="dialog-box" onClick={(e) => e.stopPropagation()}>
        <div className="dialog-title">{title}</div>
        <div className="dialog-msg">{message}</div>
        <div className="dialog-actions">
          <button className="dialog-btn-cancel" onClick={onCancel} disabled={loading}>取消</button>
          <button className="dialog-btn-danger" onClick={onConfirm} disabled={loading}>
            {loading ? "删除中..." : "确认"}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ── Repo Card ── */

function RepoCard({
  repo,
  isRenaming,
  editingName,
  onEditStart,
  onEditingNameChange,
  onEditSave,
  onEditCancel,
  onDelete,
  onClick,
}: {
  repo: RepoListItem;
  isRenaming: boolean;
  editingName: string;
  onEditStart: () => void;
  onEditingNameChange: (v: string) => void;
  onEditSave: () => void;
  onEditCancel: () => void;
  onDelete: () => void;
  onClick: () => void;
}) {
  return (
    <div className="repo-card">
      <div className="repo-card-avatar" onClick={onClick}>
        {(repo.friend_name || repo.name).charAt(0)}
      </div>
      <div className="repo-card-info" onClick={onClick}>
        {isRenaming ? (
          <input
            className="repo-card-edit-input"
            value={editingName}
            onChange={(e) => onEditingNameChange(e.target.value)}
            onBlur={onEditSave}
            onKeyDown={(e) => {
              if (e.key === "Enter") onEditSave();
              if (e.key === "Escape") onEditCancel();
            }}
            autoFocus
            onClick={(e) => e.stopPropagation()}
          />
        ) : (
          <div
            className="repo-card-name"
            onDoubleClick={onEditStart}
            title="双击重命名"
          >
            {repo.friend_name || repo.name}
          </div>
        )}
        <div className="repo-card-desc">{repo.name}</div>
        <div className="repo-card-date">
          {new Date(repo.created_at).toLocaleDateString("zh-CN")}
        </div>
      </div>
      <button
        className="repo-card-delete"
        onClick={(e) => {
          e.stopPropagation();
          onDelete();
        }}
        title="删除仓库"
      >
        ×
      </button>
    </div>
  );
}

/* ── Home Page ── */

function HomePage({ onNavImport, onNavManage }: { onNavImport: () => void; onNavManage: () => void }) {
  return (
    <div className="home-hero">
      <div className="home-hero-bg" />
      <div className="home-hero-content">
        <div className="home-logo">
          <div className="home-logo-icon">CB</div>
          <h1 className="home-title">ChatBranch</h1>
          <p className="home-subtitle">聊天世界线浏览器</p>
          <p className="home-desc">导入聊天记录，可视化时间线，探索平行时空对话</p>
        </div>
        <div className="home-actions">
          <button className="home-btn home-btn-primary" onClick={onNavImport}>
            <div className="home-btn-icon-wrapper">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="17 8 12 3 7 8" />
                <line x1="12" y1="3" x2="12" y2="15" />
              </svg>
            </div>
            <span className="home-btn-label">导入聊天</span>
            <span className="home-btn-desc">上传 WeFlow JSON 文件，开始分析</span>
          </button>
          <button className="home-btn home-btn-secondary" onClick={onNavManage}>
            <div className="home-btn-icon-wrapper">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="3" width="7" height="7" rx="1" />
                <rect x="14" y="3" width="7" height="7" rx="1" />
                <rect x="3" y="14" width="7" height="7" rx="1" />
                <rect x="14" y="14" width="7" height="7" rx="1" />
              </svg>
            </div>
            <span className="home-btn-label">仓库管理</span>
            <span className="home-btn-desc">浏览、重命名、删除已导入的记录</span>
          </button>
        </div>
      </div>
    </div>
  );
}

/* ── Repo Grid Panel ── */

function RepoGridPanel({
  repos,
  renamingId,
  editingName,
  errorMsg,
  deleting,
  deleteTarget,
  onEditStart,
  onEditingNameChange,
  onEditSave,
  onEditCancel,
  onDeleteRequest,
  onDeleteConfirm,
  onDeleteCancel,
  onClickRepo,
  onRetry,
  onBack,
}: {
  repos: RepoListItem[];
  renamingId: string | null;
  editingName: string;
  errorMsg: string;
  deleting: boolean;
  deleteTarget: RepoListItem | null;
  onEditStart: (r: RepoListItem) => void;
  onEditingNameChange: (v: string) => void;
  onEditSave: () => void;
  onEditCancel: () => void;
  onDeleteRequest: (r: RepoListItem) => void;
  onDeleteConfirm: () => void;
  onDeleteCancel: () => void;
  onClickRepo: (id: string) => void;
  onRetry: () => void;
  onBack: () => void;
}) {
  return (
    <div className="repo-manage-panel">
      <div className="repo-manage-topbar">
        <button className="repo-manage-back" onClick={onBack}>← 返回</button>
        <h2 className="repo-manage-title">仓库管理</h2>
        <div className="repo-manage-spacer" />
      </div>

      {errorMsg && (
        <div className="repo-list-overlay">
          <div className="repo-list-error">
            <div className="repo-error-icon">!</div>
            <div className="repo-error-title">加载失败</div>
            <div className="repo-error-msg">{errorMsg}</div>
            <button className="repo-error-retry" onClick={onRetry}>重试</button>
          </div>
        </div>
      )}

      {repos.length > 0 ? (
        <div className="repo-grid">
          {repos.map((repo) => (
            <RepoCard
              key={repo.id}
              repo={repo}
              isRenaming={renamingId === repo.id}
              editingName={editingName}
              onEditStart={() => onEditStart(repo)}
              onEditingNameChange={onEditingNameChange}
              onEditSave={onEditSave}
              onEditCancel={onEditCancel}
              onDelete={() => onDeleteRequest(repo)}
              onClick={() => onClickRepo(repo.id)}
            />
          ))}
        </div>
      ) : (
        <div className="repo-list-overlay">
          <div className="repo-list-empty">
            <div className="repo-empty-icon">0</div>
            <div className="repo-status-text">还没有聊天记录</div>
            <div className="repo-status-sub">导入 WeFlow JSON 文件开始分析</div>
          </div>
        </div>
      )}

      {deleteTarget && (
        <ConfirmDialog
          title="删除仓库"
          message={`确定要删除「${deleteTarget.friend_name || deleteTarget.name}」的聊天记录吗？此操作不可恢复。`}
          onConfirm={onDeleteConfirm}
          onCancel={onDeleteCancel}
          loading={deleting}
        />
      )}
    </div>
  );
}

/* ── Main Client Component ── */

export default function RepoListClient({
  initialRepos,
}: {
  initialRepos: RepoListItem[];
}) {
  const router = useRouter();
  const [view, setView] = useState<"home" | "manage">("home");
  const [repos, setRepos] = useState<RepoListItem[]>(initialRepos);
  const [errorMsg, setErrorMsg] = useState("");

  // Rename
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState("");

  // Delete
  const [deleteTarget, setDeleteTarget] = useState<RepoListItem | null>(null);
  const [deleting, setDeleting] = useState(false);

  const fetchRepos = useCallback(async () => {
    try {
      const { listRepos } = await import("@/lib/api");
      const data = await listRepos();
      setRepos(data);
      setErrorMsg("");
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "无法连接到服务器");
    }
  }, []);

  // ── Handlers ──

  const handleClick = useCallback(
    (repoId: string) => {
      if (renamingId) return;
      router.push(`/repo/${repoId}`);
    },
    [router, renamingId],
  );

  const handleEditStart = useCallback((repo: RepoListItem) => {
    setRenamingId(repo.id);
    setEditingName(repo.friend_name || repo.name);
  }, []);

  const handleEditSave = useCallback(async () => {
    if (!renamingId) return;
    const newName = editingName.trim();
    if (!newName) {
      setRenamingId(null);
      return;
    }
    setRepos((prev) =>
      prev.map((r) =>
        r.id === renamingId ? { ...r, friend_name: newName } : r,
      ),
    );
    setRenamingId(null);
    try {
      await renameRepo(renamingId, newName);
    } catch {
      fetchRepos();
    }
  }, [renamingId, editingName, fetchRepos]);

  const handleEditCancel = useCallback(() => {
    setRenamingId(null);
  }, []);

  const handleDeleteRequest = useCallback((repo: RepoListItem) => {
    setDeleteTarget(repo);
  }, []);

  const handleDeleteConfirm = useCallback(async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await deleteRepo(deleteTarget.id);
      setRepos((prev) => prev.filter((r) => r.id !== deleteTarget.id));
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "删除失败，请检查网络连接";
      setErrorMsg(msg);
    }
    setDeleting(false);
    setDeleteTarget(null);
  }, [deleteTarget]);

  const handleDeleteCancel = useCallback(() => {
    setDeleteTarget(null);
  }, []);

  return (
    <div className="repo-list-page">
      {view === "home" && (
        <HomePage
          onNavImport={() => router.push("/import")}
          onNavManage={() => setView("manage")}
        />
      )}

      {view === "manage" && (
        <RepoGridPanel
          repos={repos}
          renamingId={renamingId}
          editingName={editingName}
          errorMsg={errorMsg}
          deleting={deleting}
          deleteTarget={deleteTarget}
          onEditStart={handleEditStart}
          onEditingNameChange={setEditingName}
          onEditSave={handleEditSave}
          onEditCancel={handleEditCancel}
          onDeleteRequest={handleDeleteRequest}
          onDeleteConfirm={handleDeleteConfirm}
          onDeleteCancel={handleDeleteCancel}
          onClickRepo={handleClick}
          onRetry={fetchRepos}
          onBack={() => {
            setView("home");
            setErrorMsg("");
          }}
        />
      )}
    </div>
  );
}