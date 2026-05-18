"use client";

import { useRef, useEffect, useCallback, useState } from "react";
import { Message } from "@/types";
import ChatMessageComponent from "./ChatMessage";

interface ChatPanelProps {
  summary: string | null;
  messages: Message[];
  onSend: (text: string) => void;
}

export default function ChatPanel({ summary, messages, onSend }: ChatPanelProps) {
  const [inputValue, setInputValue] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const hasContent = summary !== null;

  const handleSend = useCallback(() => {
    const text = inputValue.trim();
    if (!text) return;
    onSend(text);
    setInputValue("");
  }, [inputValue, onSend]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter") handleSend();
    },
    [handleSend],
  );

  return (
    <div className="branch-chat-fixed">
      {/* Placeholder when no topic selected */}
      <div className={`branch-placeholder ${!hasContent ? "visible" : ""}`}>
        点击 branch 线上的 topic 点，查看该 topic 的聊天记录并继续进行平行时空对话。
        <br />
        摘要始终只显示在 chat 区域上方。
      </div>

      {/* Summary */}
      <div className={`topic-summary-inline ${hasContent ? "visible" : ""}`}>
        {summary}
      </div>

      {/* Chat panel */}
      <div className={`chat-panel ${hasContent ? "visible" : ""}`}>
        <div className="chat-messages">
          {messages.map((msg) => (
            <ChatMessageComponent key={msg.id} message={msg} />
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className="chat-composer">
          <input
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="继续这条平行时空对话..."
          />
          <button onClick={handleSend}>发送</button>
        </div>
      </div>
    </div>
  );
}