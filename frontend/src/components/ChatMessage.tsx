"use client";

import { Message } from "@/types";

interface ChatMessageProps {
  message: Message;
}

export default function ChatMessageComponent({ message }: ChatMessageProps) {
  return <div className={`chat-message ${message.role}`}>{message.text}</div>;
}