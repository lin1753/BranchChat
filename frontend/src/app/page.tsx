import { RepoListItem } from "@/lib/api";
import RepoListClient from "@/components/RepoListClient";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function getRepos(): Promise<RepoListItem[]> {
  try {
    const res = await fetch(`${API_BASE}/api/repos`, { cache: "no-store" });
    const body = await res.json();
    if (!res.ok) return [];
    return (body.data as RepoListItem[]) ?? [];
  } catch {
    return [];
  }
}

export default async function HomePage() {
  const repos = await getRepos();

  return <RepoListClient initialRepos={repos} />;
}