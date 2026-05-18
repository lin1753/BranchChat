"use client";

import { useEffect, RefObject } from "react";

/**
 * Enables natural vertical scrolling for the branch timeline.
 * Mirrors the behavior of timeline-scroll.js js-branch-wheel-scroll.
 */
export function useBranchTimelineScroll(viewportRef: RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) return;

    const handleWheel = (e: WheelEvent) => {
      if (Math.abs(e.deltaY) >= Math.abs(e.deltaX)) {
        e.preventDefault();
        viewport.scrollTop += e.deltaY;
      }
    };

    viewport.addEventListener("wheel", handleWheel, { passive: false });

    return () => {
      viewport.removeEventListener("wheel", handleWheel);
    };
  }, [viewportRef]);
}