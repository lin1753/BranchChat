# Plan: Frontend UI Refactor — Interweaving Timelines Design

**Date:** 2026-05-04
**Status:** Final
**Complexity:** HIGH (multi-component layout engine + visual overhaul)

**All design decisions resolved:**
- Intersection: Fixed (node scrolls/animates to the crosshair point)
- Horizontal timeline: Freezes while vertical topics are visible
- Accent color: Subtle single accent — desaturated blue-gray (#6979F8 range), used only for active node rings and selected states
- Chat panel: Slide-in from right, single conversation at a time

---

## Context

The ChatBranch frontend currently uses a Google Material aesthetic (blue accents, Google Sans font, standard card layouts) with linear horizontal/vertical timelines that do not interconnect visually. The user wants a complete layout and visual overhaul centered on an "interweaving timelines" concept where horizontal and vertical timelines form a fixed cruciform intersection, with a slide-in chat panel.

**Scope:** Frontend only. API layer (`lib/api.ts`) and types (`types/api.ts`) are frozen. Backend is untouched.

**Stack:** Next.js 15 + React 19 + Tailwind CSS 4

---

## Work Objectives

1. Replace the entire CSS variable system from Google Material to a bright-minimal Apple Notes/Linear style
2. Redesign the landing page with the new aesthetic
3. Rebuild the repo detail page around the interweaving timelines (cruciform) layout
4. Implement a slide-in chat panel from the right
5. Redesign remaining pages (repos list, import, diff report) to match the new style
6. Update AppShell to match the new design language

---

## Guardrails

**Must Have:**
- Fixed cruciform intersection (horizontal + vertical timeline lines) that stays positioned relative to the viewport
- Horizontal timeline runs full width; vertical runs downward from intersection, biased top-left
- Slide-in chat panel from the right when a topic is clicked
- Bright minimal style: white background, ultra-fine gray lines, glowing timeline lines with subtle flow animation
- Timeline nodes as refined rings (not solid dots)
- All 5 pages redesigned
- Existing API and types untouched

**Must NOT Have:**
- Backend changes of any kind
- API or type changes
- New npm dependencies (use only Tailwind CSS 4 built-ins + custom CSS)
- Complex state management libraries (use React state)
- Multiple chat panels open simultaneously

---

## Task Flow

### Step 1: CSS Variable System Redesign

**What:**
Replace all `:root` CSS variables in `globals.css` with the new design token system. Replace the Google Sans font family with the system-native font stack. Replace all Google Material animations with the new set.

**New Design Tokens:**

```
Color Palette (Apple Notes / Linear inspired with subtle accent):
- Background hierarchy: white → #fafafa → #f5f5f5 → #ebebeb
- Text hierarchy: #1a1a1a (primary), #666666 (secondary), #999999 (muted/disabled)
- Accent: #6979F8 (desaturated blue, used only for active rings + selected states)
- Timeline lines: #e5e5e5 (default), #d0d0d0 (hover), #1a1a1a (active/selected)
- Node rings: border-only, transparent fill; active = accent fill (#6979F8) + subtle glow

Shadow tokens:
- Subtle card shadow for panels
- Glow shadow for active timeline lines (box-shadow with spread)

Line weight tokens:
- --line-weight-default: 1px
- --line-weight-active: 2px

Animation tokens:
- --duration-fast: 150ms
- --duration-normal: 250ms
- --duration-slow: 400ms
- --ease-out: cubic-bezier(0.16, 1, 0.3, 1)

Font stack:
system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif

Type scale (Apple-style):
- body: 14px
- small: 12px
- caption: 11px
- title: 17px (semibold)
- heading: 22px (semibold)
```

**Key animations to define:**
1. `@keyframes timeline-flow` — subtle gradient-position animation for the active timeline line (shimmer/flow effect)
2. `@keyframes slide-in-right` — chat panel entrance from right
3. `@keyframes node-pulse` — subtle ring expansion on node selection
4. `@keyframes fade-in` — general fade for content appearing

**Files affected:**
- `app/globals.css` — complete rewrite of CSS variables, animations, and base styles

**Acceptance criteria:**
- All CSS variables replaced with new design tokens
- Font stack switched to system-native
- New keyframe animations defined
- No Google Material remnants (no #1a73e8, no Google Sans, no Google-style shadows)
- Tailwind v4 `@theme` block updated to reference new tokens

---

### Step 2: Landing Page Redesign

**What:**
Rewrite `app/page.tsx` with the new visual style. Minimal, centered, refined.

**Design spec:**
- Typography-forward: large title with generous tracking
- Two CTA cards with ultra-fine borders and subtle hover lift
- Ring-shaped icon containers (circle outline, no fill)
- Hover: border darkens slightly, subtle shadow lift
- Background: solid white, no gradient

**Files affected:**
- `app/page.tsx`

**Acceptance criteria:**
- Landing page uses new CSS variable tokens
- Cards have refined ring-style icons
- Hover effects are subtle (border darken + micro-lift)
- No Google Material styling remains

---

### Step 3: AppShell Redesign

**What:**
Redesign the top navigation bar to match the new minimal style.

**Changes:**
- Thin 1px bottom border
- Reduced height: h-10 or h-11 instead of h-12
- Lighter font weight for title
- Back button as a subtle `<` with circle hover state
- No background color (transparent, letting page bg show through)

**Files affected:**
- `components/AppShell.tsx`

**Acceptance criteria:**
- Header matches new design language
- Thin border, light weight, transparent background
- Works correctly on all pages that use AppShell

---

### Step 4: Cruciform Timeline Architecture (Core Feature)

**What:**
This is the hardest part. Build the interweaving timeline system in `components/TimelineCross.tsx` and refactor the repo detail page to use it.

**Architecture Decisions:**

**A. Layout Grid Structure:**

The repo detail page uses a CSS Grid with named areas:

```
+---------------------------+---------------------------+
|                                                       |
|              HORIZONTAL TIMELINE (full width)          |
|                                                       |
+--- CROSS INTERSECTION -----+---- CHAT PANEL AREA -----+
|                             |                          |
|   VERTICAL TIMELINE         |   (slide-in from right)  |
|   (topics list)             |                          |
|   grows downward            |                          |
|   from intersection         |                          |
|                             |                          |
+-----------------------------+--------------------------+
```

The cross intersection point is at `left: ~25%` of viewport width (top-left biased), `top: ~25%` of viewport height.

**B. Coordinate System:**

- The horizontal timeline line is a 1px element positioned at a fixed Y coordinate within a header strip (approximately 25% from the viewport top)
- The vertical timeline line extends downward from the same intersection point
- The horizontal line spans full width; active segment (between drill-down path and intersection) glows
- The intersection point is fixed relative to the viewport — it does not scroll with content below
- **Horizontal timeline freezes when vertical topics are visible** — drill-up is blocked while a day node is selected and vertical topics are shown. User must dismiss the vertical timeline (re-click the day node) to re-enable horizontal drill-up.

**C. Implementation Approach:**

1. **TimelineCross component** — container that manages the intersection point
2. **HorizontalLine component** — renders the full-width horizontal timeline with year/month/day nodes distributed along it, and the drill-down behavior preserved from `MainTimeline.tsx`
3. **VerticalLine component** — renders a vertical line from the intersection point downward, with topic nodes distributed along it (preserves behavior from `BranchTimeline.tsx`)
4. **IntersectionDot** — a small ring element at the cross point, subtly animated

**D. Animation Strategy:**

Timeline line glow/flow effect:
- Active horizontal line segment (between selected ancestor and selected node): 2px, slightly darker, with `box-shadow: 0 0 6px rgba(0,0,0,0.08)` for subtle glow
- Flow animation: `background: linear-gradient(90deg, #e5e5e5 0%, #ccc 50%, #e5e5e5 100%)` with `background-size: 200% 100%` animated via `background-position` — creates a subtle "light moving along the line" effect
- Animation runs only on the currently active segment
- Node rings: 2px border, transparent fill, scales slightly on hover

**E. Responsive Notes:**

The cruciform layout requires a minimum viewport width (~900px) to function properly. Below that, the cross collapses to a simpler vertical-only layout (acceptable for MVP — noted as a future enhancement).

**Files affected:**
- `components/TimelineCross.tsx` — NEW, the main container
- `components/HorizontalTimeline.tsx` — NEW, horizontal line + nodes
- `components/VerticalTimeline.tsx` — NEW, vertical line + topics
- `components/TimelineNode.tsx` — NEW, ring-style node component
- `app/repos/[id]/page.tsx` — major refactor to use TimelineCross

**Acceptance criteria:**
- Horizontal line spans full width at a fixed Y position in the upper portion
- Vertical line descends from the intersection point (top-left biased, ~25% left)
- Intersection point is visually a ring where both lines meet
- Selecting a year/month/day drills down on horizontal; selecting a day reveals topics on vertical
- Active line segment has subtle glow + flow animation
- Nodes are ring-style (border only, filled when active)
- Resizing the viewport does not break the cross layout
- Existing drill-down logic from MainTimeline is preserved

---

### Step 5: Slide-in Chat Panel

**What:**
When a topic on the vertical timeline is clicked, a chat panel slides in from the right side of the viewport. Only one conversation at a time.

**Design spec:**
- Panel width: ~420px on desktop
- Slides in from right edge with `transform: translateX()` + opacity transition
- Panel has a subtle left border and shadow
- Contains BranchChat component (preserved with visual refresh)
- Close button (X) in panel header
- Clicking a different topic replaces the current chat (panel stays open, content swaps)
- The timeline cross remains visible to the left of the panel

**Layout approach:**
- The chat panel is absolutely positioned or uses a fixed-position overlay within the repo page
- It occupies the right portion, leaving the cross visible on the left
- On narrow screens (<900px), panel goes full-width

**Files affected:**
- `components/ChatPanel.tsx` — NEW, slide-in panel wrapper
- `components/BranchChat.tsx` — visual refresh (remove Google Material styles, use new tokens)
- `app/repos/[id]/page.tsx` — integrate ChatPanel

**Acceptance criteria:**
- Panel slides in smoothly from the right on topic click
- Panel shows BranchChat with the new visual style
- Close button dismisses panel
- Clicking a new topic replaces content in the same panel
- Timeline cross remains visible and positioned correctly

---

### Step 6: Remaining Page Redesigns

**What:**
Refresh repos list, import, and diff report pages with new design tokens.

**Repos list (`app/repos/page.tsx`):**
- Thinner card borders
- Ring-style status indicators
- Lighter typography
- Hover: subtle border darken, no strong shadows

**Import page (`app/import/page.tsx`):**
- Thinner borders on all inputs
- Refined drop zone with ring-style dashed border
- Submit button as outline ring style by default, fills on hover
- Progress bar: thinner, with subtle animation

**Diff report (`components/DiffReport.tsx` + `app/diff/[id]/page.tsx`):**
- Thinner section dividers
- Lighter typography hierarchy
- Metric rows with minimal styling

**Files affected:**
- `app/repos/page.tsx`
- `app/import/page.tsx`
- `app/diff/[id]/page.tsx`
- `components/DiffReport.tsx`

**Acceptance criteria:**
- All pages use new CSS variable tokens
- Consistent visual language across all pages
- No Google Material remnants on any page

---

## Detailed TODO with Acceptance Criteria

### TODO 1: Redesign CSS variable system
- [ ] Replace all `:root` variables in `globals.css` with new design tokens
- [ ] Switch font family to system-native stack
- [ ] Define new animation keyframes (timeline-flow, slide-in-right, node-pulse, fade-in)
- [ ] Remove Google Material colors, shadows, radii entirely
- [ ] Update body styles
- **Verify:** Page loads with new tokens; all `var(--*)` references still resolve; no `#1a73e8` anywhere in CSS

### TODO 2: Redesign landing page
- [ ] Rewrite `app/page.tsx` with new tokens and ring-style CTA cards
- [ ] Typography-forward hero section
- [ ] Subtle hover effects (no strong shadows)
- **Verify:** Landing page renders with new aesthetic; hover states work; no Google styles

### TODO 3: Redesign AppShell
- [ ] Thin 1px bottom border, reduced height, lighter font weight
- [ ] Transparent background, subtle back button with circle hover state
- **Verify:** Header appears correctly on all pages; back navigation works

### TODO 4: Build TimelineCross and cruciform layout
- [ ] Create `components/TimelineCross.tsx` with grid layout
- [ ] Create `components/HorizontalTimeline.tsx` with ring nodes and flow animation
- [ ] Create `components/VerticalTimeline.tsx` with ring nodes
- [ ] Create `components/TimelineNode.tsx` for reusable ring-style nodes
- [ ] Set intersection point at top-left-biased position (~25% left, ~25% top)
- [ ] Implement glow + flow animation on active line segments
- [ ] Wire up existing drill-down state from MainTimeline
- [ ] Refactor `app/repos/[id]/page.tsx` to use TimelineCross
- **Verify:** Horizontal line renders full-width; vertical line descends from intersection; drill-down works; animations play on active segments; nodes are rings

### TODO 5: Build slide-in ChatPanel
- [ ] Create `components/ChatPanel.tsx` with slide-in animation
- [ ] Position panel on right side, leaving timeline cross visible
- [ ] Support close (dismiss) and content replacement
- [ ] Integrate BranchChat inside panel
- [ ] Visually refresh `components/BranchChat.tsx` (new tokens, no Google styles)
- **Verify:** Panel slides in on topic click; shows chat; close works; swapping topics works; layout does not break

### TODO 6: Redesign remaining pages
- [ ] Refresh `app/repos/page.tsx` with new tokens
- [ ] Refresh `app/import/page.tsx` with new tokens
- [ ] Refresh `app/diff/[id]/page.tsx` with new tokens
- [ ] Refresh `components/DiffReport.tsx` with new tokens
- **Verify:** All pages consistent; no Google Material remnants; all interactions work

---

## Component Inventory

### New components to create:
| Component | Path | Purpose |
|---|---|---|
| TimelineCross | `components/TimelineCross.tsx` | Cruciform timeline container |
| HorizontalTimeline | `components/HorizontalTimeline.tsx` | Full-width horizontal line + year/month/day ring nodes |
| VerticalTimeline | `components/VerticalTimeline.tsx` | Vertical line + topic ring nodes |
| TimelineNode | `components/TimelineNode.tsx` | Reusable ring-style node (year/month/day/topic) |
| ChatPanel | `components/ChatPanel.tsx` | Slide-in panel from the right |

### Existing components to modify:
| Component | Change |
|---|---|
| AppShell | New minimal style (thinner, lighter) |
| BranchChat | Visual refresh (new tokens, remove Google style) |
| DiffReport | Visual refresh (new tokens) |
| MainTimeline | Logic extracted; rendered obsolete, can be deleted after migration |
| BranchTimeline | Logic extracted; rendered obsolete, can be deleted after migration |

### Pages to modify:
| Page | Change |
|---|---|
| app/page.tsx | Full redesign |
| app/import/page.tsx | Visual refresh |
| app/repos/page.tsx | Visual refresh |
| app/repos/[id]/page.tsx | Major refactor for cruciform layout |
| app/diff/[id]/page.tsx | Visual refresh |
| app/layout.tsx | Possibly minor; review font loading |

### Untouched files:
| File | Reason |
|---|---|
| lib/api.ts | Frozen — API contract unchanged |
| types/api.ts | Frozen — type definitions unchanged |

---

## Implementation Order

1. **CSS variable system** (Step 1) — foundation everything else depends on
2. **AppShell** (Step 3) — used by all pages, do it early
3. **Landing page** (Step 2) — quick win, establishes visual language
4. **TimelineNode** (Step 4 partial) — reusable primitive needed by both timelines
5. **HorizontalTimeline** (Step 4 partial) — builds on TimelineNode
6. **VerticalTimeline** (Step 4 partial) — builds on TimelineNode
7. **TimelineCross** (Step 4 partial) — combines H + V timelines
8. **Repo detail page refactor** (Step 4 final) — integrates TimelineCross
9. **ChatPanel + BranchChat refresh** (Step 5)
10. **Remaining page redesigns** (Step 6) — repos list, import, diff

---

## Key Technical Decisions

### 1. Intersection Point Positioning

The intersection point is defined by CSS custom properties:
```css
--cross-x: 25%;  /* from left edge of viewport */
--cross-y: 25%;  /* from top edge of viewport */
```

The horizontal line element is positioned absolutely within a relative container at `top: var(--cross-y)`. The vertical line starts at `left: var(--cross-x); top: var(--cross-y)` and extends down with `height: calc(100vh - var(--cross-y))`.

### 2. Glow/Flow Animation

```css
.timeline-line-active {
  height: 2px;
  background: linear-gradient(
    90deg,
    var(--line-color) 0%,
    var(--line-color-active) 50%,
    var(--line-color) 100%
  );
  background-size: 200% 100%;
  animation: timeline-flow 3s ease-in-out infinite;
  box-shadow: 0 0 8px rgba(105, 121, 248, 0.15);
}

@keyframes timeline-flow {
  0%, 100% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
}
```

### 3. Ring Node Style

```css
.timeline-node {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 2px solid var(--line-color);
  background: transparent;
  transition: border-color 150ms, box-shadow 150ms, transform 150ms;
}
.timeline-node:hover {
  border-color: var(--line-color-hover);
  transform: scale(1.1);
}
.timeline-node.active {
  border-color: var(--accent);
  background: var(--accent);
  box-shadow: 0 0 12px rgba(105, 121, 248, 0.25);
}
```

### 4. Chat Panel Slide-in

```css
.chat-panel {
  position: fixed;
  top: 0;
  right: 0;
  width: 420px;
  height: 100vh;
  transform: translateX(100%);
  transition: transform 350ms cubic-bezier(0.16, 1, 0.3, 1);
  z-index: 50;
}
.chat-panel.open {
  transform: translateX(0);
}
```

---

## Resolved Design Decisions

All open questions resolved with the user:

1. **Intersection point**: Fixed — selected node scrolls/animates to the fixed crosshair point (Option A, simpler)
2. **Horizontal timeline freeze**: Yes — horizontal timeline locks while viewing vertical topics, preventing drill-up until topics dismissed
3. **Accent color**: Subtle single accent — desaturated blue (#6979F8), used only for active node rings and selected states, never for text or backgrounds