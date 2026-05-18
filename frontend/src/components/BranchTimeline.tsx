"use client";

import { useRef, useEffect, useCallback, useState } from "react";
import { BranchTopic, Message } from "@/types";
import { BRANCH_CROSS_Y } from "@/data/mock";
import { useBranchTimelineScroll } from "@/hooks/useBranchTimelineScroll";
import BranchTopicComponent from "./BranchTopic";
import ChatMessageComponent from "./ChatMessage";

interface BranchTimelineProps {
  topics: BranchTopic[];
  activeTopicId: string | null;
  summary: string | null;
  messages: Message[];
  sendLoading?: boolean;
  loading?: boolean;
  onTopicClick: (topicId: string) => void;
  onSend: (text: string) => void;
}

export default function BranchTimeline({
  topics,
  activeTopicId,
  summary,
  messages,
  sendLoading = false,
      loading = false,
  onTopicClick,
  onSend,
}: BranchTimelineProps) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  useBranchTimelineScroll(viewportRef);

  const [scrollTop, setScrollTop] = useState(0);
  const [inputValue, setInputValue] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const hasContent = summary !== null;

  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    const firstBelow = topics.find((t) => t.y + 22 > BRANCH_CROSS_Y);
    if (firstBelow) {
      vp.scrollTop = firstBelow.y - 40;
    }
  }, [topics]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleScroll = useCallback(() => {
    const vp = viewportRef.current;
    if (vp) setScrollTop(vp.scrollTop);
  }, []);

  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    vp.addEventListener("scroll", handleScroll, { passive: true });
    return () => vp.removeEventListener("scroll", handleScroll);
  }, [handleScroll]);

  const handleTopicClick = useCallback(
    (topicId: string) => onTopicClick(topicId),
    [onTopicClick],
  );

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
    <div className="branch-stage" ref={stageRef}>
      <div className="branch-fixed-line" />

      <div className="branch-viewport" ref={viewportRef}>
        <div className="branch-nodes-track">
          {topics.map((topic) => {
            const nodeCenterY = topic.y + 22 - scrollTop;
            const stageCrossY = 140;
            const isAboveCross = nodeCenterY < stageCrossY;
            const isBelowCross = nodeCenterY >= stageCrossY;

            return (
              <BranchTopicComponent
                key={topic.id}
                topic={topic}
                isActive={topic.id === activeTopicId}
                isAboveCross={isAboveCross}
                isBelowCross={isBelowCross}
                onClick={handleTopicClick}
              />
            );
          })}
        </div>
      </div>

      <div className="branch-chat-fixed">
        {/* Loading state */}
        {loading && (
          <div className="branch-placeholder visible">
            <div className="status-content">
              <div className="status-spinner" />
              <div style={{ marginTop: 12 }}>正在加载分支数据...</div>
            </div>
          </div>
        )}

        {/* Empty state after loading */}
        {!loading && topics.length === 0 && (
          <div className="branch-placeholder visible">
            <div className="status-content">
              <div style={{ marginTop: 12, color: "#7b7b74" }}>该节点暂无分支数据</div>
            </div>
          </div>
        )}

        {/* Placeholder when no topic selected */}
        {topics.length > 0 && (
          <div className={`branch-placeholder ${!hasContent ? "visible" : ""}`}>
            点击 branch 线上的 topic 点，查看该 topic 的聊天记录并继续进行平行时空对话。
            <br />
            摘要始终只显示在 chat 区域上方。
          </div>
        )}

        <div className={`topic-summary-inline ${hasContent ? "visible" : ""}`}>
          {summary}
        </div>

        <div className={`chat-panel ${hasContent ? "visible" : ""}`}>
          <div className="chat-messages">
            {messages.map((msg) => (
              <ChatMessageComponent key={msg.id} message={msg} />
            ))}
            {sendLoading && (
              <div className="chat-message friend" style={{ opacity: 0.6 }}>
                <div className="status-spinner" style={{ width: 16, height: 16 }} />
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="chat-composer">
            <input
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="继续这条平行时空对话..."
              disabled={sendLoading}
            />
            <button onClick={handleSend} disabled={sendLoading}>
              {sendLoading ? "发送中..." : "发送"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}