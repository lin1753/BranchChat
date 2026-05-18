import { RepoInfo } from "@/types";

export default function TopSummary({ repo }: { repo: RepoInfo }) {
  return (
    <div className="top-summary">
      <div className="name">{repo.name}</div>
      <div className="sub">{repo.subtitle}</div>
      <div className="stats">
        {repo.messageCount} 条消息　{repo.sessionCount} 个会话　{repo.branchCount} 个分支
      </div>
    </div>
  );
}