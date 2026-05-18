export interface MainNode {
  id: string;
  date: string;
  title: string;
  x: number;
  isAnchor?: boolean;
}

export interface BranchTopic {
  id: string;
  branchId: string;
  time: string;
  y: number;
  summary: string;
  messages: Message[];
}

export interface Message {
  id: string;
  role: "friend" | "user";
  text: string;
}

export interface RepoInfo {
  name: string;
  subtitle: string;
  messageCount: number;
  sessionCount: number;
  branchCount: number;
}

export type ViewMode = "main-only" | "branch-open";