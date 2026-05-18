"use client";

import { useState, useCallback, useRef } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

/**
 * Upload a WeFlow JSON file and create a repo.
 * Uses fetch directly (not the api.ts helper) because this is multipart/form-data.
 */
async function uploadImport(file: File, repoName: string, friendName: string) {
  const form = new FormData();
  form.append("file", file);
  form.append("repo_name", repoName);
  form.append("friend_name", friendName);

  const res = await fetch(`${API_BASE}/api/imports`, {
    method: "POST",
    body: form,
  });

  const body = await res.json();

  if (!res.ok) {
    const err = body?.error;
    throw new Error(err?.message || `导入失败 (HTTP ${res.status})`);
  }

  return body.data as {
    repo_id: string;
    repo_name: string;
    friend_name: string;
    import_summary: {
      message_count: number;
      commit_count: number;
      snapshot_count: number;
    };
  };
}

export default function ImportPage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [file, setFile] = useState<File | null>(null);
  const [repoName, setRepoName] = useState("");
  const [friendName, setFriendName] = useState("");
  const [status, setStatus] = useState<"idle" | "uploading" | "success" | "error">("idle");
  const [errorMsg, setErrorMsg] = useState("");
  const [result, setResult] = useState<{
    repo_id: string;
    message_count: number;
    commit_count: number;
    snapshot_count: number;
  } | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const isValid = file && repoName.trim() && friendName.trim();

  const handleSubmit = useCallback(async () => {
    if (!file || !repoName.trim() || !friendName.trim()) return;
    setStatus("uploading");
    try {
      const data = await uploadImport(file, repoName.trim(), friendName.trim());
      setResult({
        repo_id: data.repo_id,
        message_count: data.import_summary.message_count,
        commit_count: data.import_summary.commit_count,
        snapshot_count: data.import_summary.snapshot_count,
      });
      setStatus("success");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "导入失败");
      setStatus("error");
    }
  }, [file, repoName, friendName]);

  const handleFileChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (f) {
      setFile(f);
      if (!repoName) setRepoName(f.name.replace(/\.[^.]+$/, ""));
    }
  }, [repoName]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const f = e.dataTransfer.files?.[0];
    if (f) {
      setFile(f);
      if (!repoName) setRepoName(f.name.replace(/\.[^.]+$/, ""));
    }
  }, [repoName]);

  const handleGoToRepo = useCallback(() => {
    if (result) {
      router.push(`/repo/${result.repo_id}`);
    }
  }, [result, router]);

  const handleReset = useCallback(() => {
    setFile(null);
    setRepoName("");
    setFriendName("");
    setStatus("idle");
    setErrorMsg("");
    setResult(null);
  }, []);

  return (
    <div className="import-page">
      <Link href="/" className="import-back-link">← 返回仓库列表</Link>

      <div className="import-container">
        <h1 className="import-title">导入聊天记录</h1>
        <p className="import-sub">上传 WeFlow JSON 格式的聊天导出文件</p>

        {/* File drop zone */}
        <div
          className={`import-dropzone ${dragOver ? "drag-over" : ""} ${file ? "has-file" : ""}`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".json,.txt"
            className="import-file-input"
            onChange={handleFileChange}
          />
          {file ? (
            <div className="import-file-info">
              <div className="import-file-icon">📄</div>
              <div className="import-file-name">{file.name}</div>
              <div className="import-file-size">{(file.size / 1024).toFixed(1)} KB</div>
              <div className="import-file-change">点击更换文件</div>
            </div>
          ) : (
            <div className="import-dropzone-empty">
              <div className="import-dropzone-icon">+</div>
              <div className="import-dropzone-text">拖拽文件到此处，或点击选择</div>
              <div className="import-dropzone-hint">支持 .json / .txt 格式</div>
            </div>
          )}
        </div>

        {/* Form fields */}
        <div className="import-form">
          <label className="import-label">
            <span>仓库名称</span>
            <input
              className="import-input"
              value={repoName}
              onChange={(e) => setRepoName(e.target.value)}
              placeholder="如: 徐锦龙聊天记录"
              disabled={status === "uploading"}
            />
          </label>

          <label className="import-label">
            <span>好友备注</span>
            <input
              className="import-input"
              value={friendName}
              onChange={(e) => setFriendName(e.target.value)}
              placeholder="如: 徐锦龙"
              disabled={status === "uploading"}
            />
          </label>
        </div>

        {/* Submit */}
        {status === "idle" && (
          <button
            className="import-submit"
            disabled={!isValid}
            onClick={handleSubmit}
          >
            开始导入
          </button>
        )}

        {/* Uploading */}
        {status === "uploading" && (
          <div className="import-progress">
            <div className="status-spinner" />
            <span>正在导入并分析聊天记录...</span>
          </div>
        )}

        {/* Success */}
        {status === "success" && result && (
          <div className="import-result success">
            <div className="import-result-title">导入成功</div>
            <div className="import-result-stats">
              <div className="import-stat">
                <div className="import-stat-num">{result.message_count}</div>
                <div className="import-stat-label">条消息</div>
              </div>
              <div className="import-stat">
                <div className="import-stat-num">{result.commit_count}</div>
                <div className="import-stat-label">个会话</div>
              </div>
              <div className="import-stat">
                <div className="import-stat-num">{result.snapshot_count}</div>
                <div className="import-stat-label">个快照</div>
              </div>
            </div>
            <div className="import-result-actions">
              <button className="import-btn-primary" onClick={handleGoToRepo}>
                查看时间线
              </button>
              <button className="import-btn-secondary" onClick={handleReset}>
                继续导入
              </button>
            </div>
          </div>
        )}

        {/* Error */}
        {status === "error" && (
          <div className="import-result error">
            <div className="import-result-title">导入失败</div>
            <div className="import-error-msg">{errorMsg}</div>
            <div className="import-result-actions">
              <button className="import-btn-primary" onClick={handleReset}>
                重试
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}