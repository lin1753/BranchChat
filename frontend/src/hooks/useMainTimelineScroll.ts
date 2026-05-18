"use client";

import { useEffect, RefObject } from "react";

/**
 * Enables horizontal scrolling via vertical mouse wheel + drag-to-scroll.
 * Mirrors the behavior of timeline-scroll.js for the main timeline.
 */
export function useMainTimelineScroll(viewportRef: RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    const viewport = viewportRef.current;
    if (!viewport) return;

    // Vertical wheel → horizontal scroll
    const handleWheel = (e: WheelEvent) => {
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        viewport.scrollLeft += e.deltaY;
      }
    };

    viewport.addEventListener("wheel", handleWheel, { passive: false });

    // Drag to scroll
    let isDown = false;
    let startX = 0;
    let startScrollLeft = 0;

    const handleMouseDown = (e: MouseEvent) => {
      isDown = true;
      startX = e.pageX;
      startScrollLeft = viewport.scrollLeft;
      viewport.style.cursor = "grabbing";
    };

    const handleMouseUp = () => {
      isDown = false;
      viewport.style.cursor = "grab";
    };

    const handleMouseLeave = () => {
      isDown = false;
      viewport.style.cursor = "grab";
    };

    const handleMouseMove = (e: MouseEvent) => {
      if (!isDown) return;
      const dx = e.pageX - startX;
      viewport.scrollLeft = startScrollLeft - dx;
    };

    viewport.addEventListener("mousedown", handleMouseDown);
    window.addEventListener("mouseup", handleMouseUp);
    viewport.addEventListener("mouseleave", handleMouseLeave);
    viewport.addEventListener("mousemove", handleMouseMove);

    return () => {
      viewport.removeEventListener("wheel", handleWheel);
      viewport.removeEventListener("mousedown", handleMouseDown);
      window.removeEventListener("mouseup", handleMouseUp);
      viewport.removeEventListener("mouseleave", handleMouseLeave);
      viewport.removeEventListener("mousemove", handleMouseMove);
    };
  }, [viewportRef]);
}