/**
 * API Client for ChatBranch backend.
 *
 * All responses follow the { "data": T } or { "error": { "code": "...", "message": "..." } } format.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

// ── Generic types ──

export interface ApiError {
  code: string;
  message: string;
}

export class ApiError extends Error {
  code: string;
  constructor(code: string, message: string) {
    super(message);
    this.code = code;
    this.name = "ApiError";
  }
}

// ── Helper ──

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  const body = await res.json();

  if (!res.ok) {
    const err = body?.error as ApiError | undefined;
    throw new ApiError(
      err?.code || "unknown",
      err?.message || `HTTP ${res.status}`,
    );
  }

  return body.data as T;
}

// ── Response types (matching backend schemas) ──

// Repo
export interface RepoStats {
  message_count: number;
  commit_count: number;
  snapshot_count: number;
  branch_count: number;
}

export interface RepoListItem {
  id: string;
  name: string;
  friend_name: string;
  status: string;
  created_at: string;
  updated_at: string | null;
  stats: RepoStats;
}

export interface RepoDetail {
  id: string;
  name: string;
  friend_name: string;
  description: string | null;
  source_type: string;
  default_branch_name: string;
  status: string;
  created_at: string;
  updated_at: string | null;
  stats: Record<string, unknown>;
}

// Timeline
export interface TimelineItem {
  commit_id: string;
  snapshot_id: string;
  commit_index: number;
  title: string;
  summary: string | null;
  timestamp_start: string;
  timestamp_end: string;
  ending_type: string;
  relationship_state: Record<string, unknown>;
}

export interface TimelineResponse {
  repo: {
    id: string;
    name: string;
    friend_name: string;
  };
  timeline: TimelineItem[];
}

// Branch
export interface BranchResponseData {
  id: string;
  repo_id: string;
  name: string;
  base_snapshot_id: string;
  base_commit_id: string;
  status: string;
  created_at: string;
  ended_at: string | null;
  ending_reason: string | null;
  ending_summary: string | null;
}

export interface BranchMessageItem {
  id: string;
  sender_role: string;
  message_text: string;
  sequence_no: number;
  sent_at: string;
}

export interface BranchMessagesResponse {
  branch_id: string;
  messages: BranchMessageItem[];
}

export interface BranchMessageResponse {
  branch_id: string;
  user_message: BranchMessageItem;
  agent_message: BranchMessageItem;
  branch_state: Record<string, unknown>;
  diff_report_id: string | null;
}

// ── API Functions ──

/** List all repositories. */
export function listRepos(): Promise<RepoListItem[]> {
  return request<RepoListItem[]>("/api/repos");
}

/** Get single repository detail. */
export function getRepo(repoId: string): Promise<RepoDetail> {
  return request<RepoDetail>(`/api/repos/${repoId}`);
}

/** Get repository timeline (commits + snapshots). */
export function getRepoTimeline(repoId: string): Promise<TimelineResponse> {
  return request<TimelineResponse>(`/api/repos/${repoId}/timeline`);
}

/** Rename a repository. */
export function renameRepo(repoId: string, name: string): Promise<RepoListItem> {
  return request<RepoListItem>(`/api/repos/${repoId}`, {
    method: "PATCH",
    body: JSON.stringify({ name }),
  });
}

/** Delete a repository. */
export function deleteRepo(repoId: string): Promise<{ deleted: boolean }> {
  return request<{ deleted: boolean }>(`/api/repos/${repoId}`, {
    method: "DELETE",
  });
}

/** Create a new branch from a snapshot. */
export function createBranch(
  repoId: string,
  baseSnapshotId: string,
): Promise<BranchResponseData> {
  return request<BranchResponseData>("/api/branches", {
    method: "POST",
    body: JSON.stringify({
      repo_id: repoId,
      base_snapshot_id: baseSnapshotId,
    }),
  });
}

/** Get branch details. */
export function getBranch(branchId: string): Promise<Record<string, unknown>> {
  return request<Record<string, unknown>>(`/api/branches/${branchId}`);
}

/** Get messages in a branch. */
export function getBranchMessages(
  branchId: string,
  limit = 100,
  offset = 0,
): Promise<BranchMessagesResponse> {
  return request<BranchMessagesResponse>(
    `/api/branches/${branchId}/messages?limit=${limit}&offset=${offset}`,
  );
}

// Commit messages (raw messages for topic points)
export interface CommitMessageItem {
  id: string;
  sender_role: string;
  sender_name: string | null;
  message_text: string;
  message_type: string;
  sent_at: string;
  sequence_no: number;
}

export interface CommitMessagesResponse {
  commit_id: string;
  messages: CommitMessageItem[];
}

/** Get raw messages belonging to a commit. */
export function getCommitMessages(commitId: string): Promise<CommitMessagesResponse> {
  return request<CommitMessagesResponse>(`/api/commits/${commitId}/messages`);
}

// Topic-grouped commit messages
export interface TopicMessageItem {
  id: string;
  sender_role: string;
  sender_name: string | null;
  message_text: string;
  message_type: string;
  sent_at: string;
  sequence_no: number;
}

export interface TopicGroup {
  title: string;
  summary: string;
  message_count: number;
  messages: TopicMessageItem[];
}

export interface CommitTopicsResponse {
  commit_id: string;
  group_by: string;
  topics: TopicGroup[];
}

/** Get commit messages grouped by LLM-identified topics. */
export function getCommitTopics(commitId: string): Promise<CommitTopicsResponse> {
  return request<CommitTopicsResponse>(`/api/commits/${commitId}/messages?group_by=topic`);
}

/** Send a message to branch and get agent reply (sync). */
export function sendBranchMessage(
  branchId: string,
  message: string,
): Promise<BranchMessageResponse> {
  return request<BranchMessageResponse>(`/api/branches/${branchId}/messages`, {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

/**
 * SSE event types from the stream endpoint.
 */
export interface SSEEvent {
  type: "user_message" | "chunk" | "reply_complete" | "branch_state" | "done" | "error";
  // user_message / reply_complete
  id?: string;
  sender_role?: string;
  message_text?: string;
  sequence_no?: number;
  sent_at?: string;
  // reply_complete only
  index?: number;
  // chunk
  text?: string;
  // branch_state
  status?: string;
  ended?: boolean;
  ending_reason?: string | null;
  ending_summary?: string | null;
  diff_report_id?: string | null;
  // error
  code?: string;
  message?: string;
}

/**
 * Send a message to branch and stream the agent reply via SSE.
 *
 * Returns an object with:
 * - stream: AsyncGenerator<SSEEvent> for reading events
 * - abort: AbortController to cancel the stream
 */
export async function* streamBranchMessage(
  branchId: string,
  message: string,
): AsyncGenerator<SSEEvent, void> {
  const res = await fetch(
    `${API_BASE}/api/branches/${branchId}/messages/stream`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    },
  );

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const err = body?.error as ApiError | undefined;
    throw new ApiError(
      err?.code || "stream_error",
      err?.message || `HTTP ${res.status}`,
    );
  }

  const reader = res.body?.getReader();
  if (!reader) throw new ApiError("stream_error", "No response body");

  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed.startsWith("data: ")) continue;
        try {
          const event: SSEEvent = JSON.parse(trimmed.slice(6));
          yield event;
          if (event.type === "done" || event.type === "error") return;
        } catch {
          // skip malformed events
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}