import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ChatBranch - 聊天关系世界线",
  description: "聊天历史分支系统",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}