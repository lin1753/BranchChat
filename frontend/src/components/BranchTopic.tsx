"use client";

import { BranchTopic } from "@/types";

interface BranchTopicProps {
  topic: BranchTopic;
  isActive: boolean;
  isAboveCross: boolean;
  isBelowCross: boolean;
  onClick: (topicId: string) => void;
}

export default function BranchTopicComponent({
  topic,
  isActive,
  isAboveCross,
  isBelowCross,
  onClick,
}: BranchTopicProps) {
  const cls = [
    "branch-topic",
    isAboveCross ? "is-above-cross" : "",
    isBelowCross ? "is-below-cross" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={cls} style={{ top: topic.y }}>
      <button
        className={`branch-node ${isActive ? "active" : ""}`}
        onClick={() => onClick(topic.id)}
        aria-label={topic.time}
      />
      <div className="branch-topic-time">{topic.time}</div>
    </div>
  );
}