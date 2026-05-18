import { MainNode } from "@/types";

interface MainNodeProps {
  node: MainNode;
  isSelected: boolean;
  isBranchOpen: boolean;
  isHistoryNode: boolean;
  onClick: (nodeId: string) => void;
}

export default function MainNodeComponent({
  node,
  isSelected,
  isBranchOpen,
  isHistoryNode,
  onClick,
}: MainNodeProps) {
  const cls = [
    "timeline-node",
    isSelected ? "selected" : "",
    node.isAnchor ? "anchor" : "",
    isBranchOpen && isHistoryNode ? "hidden-history" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className={cls} style={{ left: node.x }}>
      <button
        className="timeline-core"
        onClick={() => onClick(node.id)}
        aria-label={node.title}
      />
      <div className="timeline-label">
        <div className="node-date">{node.date}</div>
        <div className="node-title">{node.title}</div>
      </div>
    </div>
  );
}