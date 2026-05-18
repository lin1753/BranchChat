"use client";

import { useRef, useCallback, useEffect } from "react";
import { MainNode } from "@/types";
import { useMainTimelineScroll } from "@/hooks/useMainTimelineScroll";
import MainNodeComponent from "./MainNode";

interface MainTimelineProps {
  nodes: MainNode[];
  selectedNodeId: string | null;
  isBranchOpen: boolean;
  anchorNodeId: string;
  onNodeClick: (nodeId: string) => void;
}

export default function MainTimeline({
  nodes,
  selectedNodeId,
  isBranchOpen,
  anchorNodeId,
  onNodeClick,
}: MainTimelineProps) {
  const viewportRef = useRef<HTMLDivElement>(null);
  useMainTimelineScroll(viewportRef);

  const handleNodeClick = useCallback(
    (nodeId: string) => {
      onNodeClick(nodeId);
    },
    [onNodeClick],
  );

  // On branch-open: scroll viewport to left=0 smoothly, on reset scroll back to anchor center
  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    if (isBranchOpen) {
      vp.scrollTo({ left: 0, behavior: "smooth" });
    } else {
      const anchor = nodes.find((n) => n.id === anchorNodeId);
      if (anchor) {
        vp.scrollTo({ left: anchor.x - 300, behavior: "smooth" });
      }
    }
  }, [isBranchOpen, nodes, anchorNodeId]);

  // Compute the "branch mode" positions for nodes:
  // - anchor moves to x=260 (the branch line X)
  // - nodes after anchor shift accordingly
  const anchorIdx = nodes.findIndex((n) => n.id === anchorNodeId);

  function getEffectiveLeft(node: MainNode, idx: number): number {
    if (!isBranchOpen) return node.x;
    if (idx < anchorIdx) return node.x; // hidden-history handles opacity
    if (node.id === anchorNodeId) return 260;
    // future nodes: shift by (260 - anchor.x)
    const offset = 260 - nodes[anchorIdx].x;
    return node.x + offset;
  }

  return (
    <div className="timeline-stage">
      <div className="timeline-fixed-line" />
      <div className="timeline-viewport" ref={viewportRef}>
        <div className="timeline-nodes-track">
          {nodes.map((node, idx) => {
            const isHistoryNode = idx < anchorIdx;
            const effectiveLeft = getEffectiveLeft(node, idx);

            return (
              <MainNodeComponent
                key={node.id}
                node={{ ...node, x: effectiveLeft }}
                isSelected={node.id === selectedNodeId}
                isBranchOpen={isBranchOpen}
                isHistoryNode={isHistoryNode}
                onClick={handleNodeClick}
              />
            );
          })}
        </div>
      </div>
    </div>
  );
}

export { type MainTimelineProps };