# LD Prep AI — UI & Substance Overhaul Design Spec
**Date:** 2026-04-09  
**Scope:** Full frontend redesign + 5 new feature panels + upgrades to 3 existing panels

---

## 1. Goal

Elevate LD Prep AI from a functional prototype to a product on par with elite paid services (VBI, NSD, DebateDrills — $3,000–6,000/year). Two parallel tracks:

1. **Design** — visual polish, information hierarchy, panel identity, modern component system
2. **Substance** — new AI-powered features that match what elite coaches provide

No backend architecture changes. All new features use the existing FastAPI streaming pattern (`/api/*` SSE endpoints + orchestrator intent routing).

---

## 2. Design System

### 2.1 Color Palette (CSS custom properties in `index.css`)
```
--bg-base:       #09090e   (page background)
--bg-surface:    #111118   (cards, panels)
--bg-elevated:   #18181f   (inputs, sidebars)
--border:        #22222e
--border-subtle: #1a1a24

--accent-violet: #7c6fff   (primary CTA, Case Builder, nav active)
--accent-cyan:   #22d3ee   (Scout, info)
--accent-amber:  #f59e0b   (Strategy, Judge, warnings)
--accent-red:    #f87171   (Drill, errors)
--accent-green:  #34d399   (success, saved states)

--text-primary:  #f0f0f8
--text-secondary:#a0a0c0
--text-muted:    #5a5a7a
```

### 2.2 Typography Scale
- `--text-xs`: 11px / weight 500 (labels, badges)
- `--text-sm`: 13px / weight 400 (body, hints)
- `--text-base`: 14px / weight 400 (default)
- `--text-lg`: 16px / weight 600 (subheadings)
- `--text-xl`: 20px / weight 700 (panel headings)
- `--text-2xl`: 28px / weight 800 (page titles)

### 2.3 Shared Component Patterns
- **Segmented controls** replace all toggle-button rows (grouped border, single selection)
- **Gradient CTA buttons**: `linear-gradient(135deg, #7c6fff, #6c63ff)` with `box-shadow` lift on hover
- **Accent-bordered cards**: 1px border with per-panel accent color on left edge (4px)
- **Loading shimmer**: CSS `@keyframes shimmer` on skeleton divs while stream initializes
- **Page headers**: consistent `PageHeader` component — icon + title + subtitle + accent stripe

---

## 3. Sidebar Redesign

- **Brand**: Larger logo lockup, gradient `⚔` icon, "LD Prep AI" in white + "National Circuit" tagline in muted
- **Resolution**: Displays as a read-only pill when set; collapses textarea to "Edit" link. Shows topic truncated to 60 chars.
- **Nav links**: Each route gets its own accent color (Scout=cyan, Case=violet, Strategy=amber, Judge=gold, Drill=red). Active state: colored left-border + icon glow + faint bg tint.
- **Status dots** at bottom: green/grey dots for "Topic set", "Opponent scouted", "Judge loaded"

---

## 4. Existing Panel Upgrades

### 4.1 Scout Panel
- Add **"Generate Neg Blocks"** button after scout completes — calls new `/api/scout/blocks` endpoint, returns structured blocks against the opponent's known case
- Results styled in a tabbed layout: "Scouting Report" | "Weaknesses" | "Neg Blocks"

### 4.2 Case Builder Panel
- Add **"Generate Block File"** button after case is built — calls `/api/case/blocks`, returns pre-emptive blocks against the most common neg/aff responses to this case
- Style improvements: segmented controls for side, icon-labeled style cards instead of dropdown

### 4.3 Drill Panel
- **Speech timer**: real-time WPM counter + elapsed time display during drill
- **Difficulty modes**: Easy / Standard / Aggressive — passed to `/api/drill/start`
- **Post-drill debrief**: after drill ends, auto-calls `/api/drill/debrief` for a structured improvement report (drops, weak responses, pacing)
- Mic button: full pulsing ring animation (CSS keyframes) while listening

---

## 5. New Panels (5)

### 5.1 Topic Analysis (`/topic-analysis`)
**Purpose:** Deep resolution breakdown — matches what VBI topic briefs provide.  
**Inputs:** None beyond session topic.  
**Output (streamed):** Key terms defined, philosophical literature map, 3 best aff frameworks, 3 best neg frameworks, common contentions, stock objections per side.  
**Backend:** New `/api/topic-analysis` endpoint → `TopicAnalysisAgent` (or route through orchestrator with new intent).  
**Nav label:** "Topic" | icon: 📖 | accent: teal

### 5.2 Block Library (`/blocks`)
**Purpose:** Paste any argument, get a full structured block. Replaces what coaches call a "block file."  
**Inputs:** Argument text (freeform), your side (Aff/Neg), response type (Deny / Turn / Concede-Extend).  
**Output (streamed):** Structured block — tag line, 2-3 responses with evidence, extension, impact, voting issue.  
**Backend:** New `/api/blocks` endpoint → `BlockAgent`.  
**Nav label:** "Blocks" | icon: 🗂 | accent: violet

### 5.3 Theory & K Shell Generator (`/shells`)
**Purpose:** Generate complete theory or kritik shells. Replaces pre-written shell packets sold by elite programs.  
**Inputs:** Shell type (Theory / Kritik), violation/thesis (freeform), interp/alt (optional).  
**Output (streamed):** Complete shell — interp, violation, standards (with analytics), voters, 2AC responses to anticipate.  
**Backend:** New `/api/shells` endpoint → `ShellAgent`.  
**Nav label:** "Shells" | icon: 🛡 | accent: amber

### 5.4 Philosophy Coach (`/philosophy`)
**Purpose:** Deep-dive on philosophical frameworks applied to the current resolution. Matches VBI's ethics/philosophy modules.  
**Inputs:** Framework name (Kant, Util, Contractualism, Virtue Ethics, Care Ethics, etc.) + resolution context toggle.  
**Output (streamed):** Framework explained → applied to resolution → strongest aff uses → strongest neg uses → common objections + responses → key literature/authors.  
**Backend:** New `/api/philosophy` endpoint → `PhilosophyAgent`.  
**Nav label:** "Philosophy" | icon: 🧠 | accent: purple

### 5.5 Post-Round Debrief (`/debrief`)
**Purpose:** Structured post-round analysis. Matches what coaches charge $100+/session for.  
**Inputs:** Round notes (freeform textarea — paste flow, speech notes, or just describe what happened), win/loss toggle, side.  
**Output (streamed):** What was dropped, what was conceded, argument quality assessment, extensions that failed, what to research before the next round, one-paragraph summary for coach review.  
**Backend:** New `/api/debrief` endpoint → `DebriefAgent`.  
**Nav label:** "Debrief" | icon: 📝 | accent: green

---

## 6. Backend Changes Required

### New Endpoints (FastAPI, all SSE streaming)
| Endpoint | Agent | Notes |
|---|---|---|
| `POST /api/topic-analysis` | `TopicAnalysisAgent` | Uses session topic from memory |
| `POST /api/blocks` | `BlockAgent` | Takes `argument`, `side`, `response_type` |
| `POST /api/shells` | `ShellAgent` | Takes `type`, `violation`, `interp` |
| `POST /api/philosophy` | `PhilosophyAgent` | Takes `framework`, `apply_to_topic` bool |
| `POST /api/debrief` | `DebriefAgent` | Takes `notes`, `side`, `result` |
| `POST /api/scout/blocks` | extends `ScoutAgent` | Takes `name`, `school` from session |
| `POST /api/case/blocks` | extends `CaseBuilderAgent` | Uses last built case from session |
| `PUT /api/drill/start` | extends `DrillAgent` | Add `difficulty` param |
| `POST /api/drill/debrief` | extends `DrillAgent` | Auto-called after drill ends |

### Orchestrator Intents
Add 5 new intents to `_classify_intent()`:
- `topic_analysis`, `block_library`, `shell_generator`, `philosophy_coach`, `round_debrief`

### Agent Files (new)
- `agents/topic_analysis_agent.py`
- `agents/block_agent.py`
- `agents/shell_agent.py`
- `agents/philosophy_agent.py`
- `agents/debrief_agent.py`

All inherit from `BaseAgent`. Max tokens: 8096. No circuit knowledge injection (token budget).

---

## 7. Frontend File Changes

### Modified files
- `frontend/src/index.css` — full design system rewrite
- `frontend/src/App.jsx` — add 5 new routes
- `frontend/src/components/Sidebar.jsx` — full redesign
- `frontend/src/components/StreamOutput.jsx` — toolbar, section styling, animations
- `frontend/src/components/ScoutPanel.jsx` — tabs + neg blocks button
- `frontend/src/components/CaseBuilderPanel.jsx` — block file button + style controls
- `frontend/src/components/DrillPanel.jsx` — timer, difficulty, post-drill debrief

### New files
- `frontend/src/components/TopicAnalysisPanel.jsx`
- `frontend/src/components/BlockLibraryPanel.jsx`
- `frontend/src/components/ShellGeneratorPanel.jsx`
- `frontend/src/components/PhilosophyCoachPanel.jsx`
- `frontend/src/components/PostRoundDebriefPanel.jsx`
- `frontend/src/components/PageHeader.jsx` (shared)
- `frontend/src/components/SegmentedControl.jsx` (shared)

---

## 8. Out of Scope

- Authentication / user accounts
- Persistent evidence storage (database)
- Flow diagramming / visual flow tool
- Mobile responsive layout
- Tournament bracket tracking
- Tabroom API integration for live judge paradigms

---

## 9. Success Criteria

- All 10 panels functional with streaming output
- Design system consistent across all panels (no one-off inline styles)
- Scout → Neg Blocks flow works end-to-end
- Case Builder → Block File flow works end-to-end
- All 5 new agents return substantive, circuit-quality output
- Drill timer + debrief functional
- All 136 existing tests still pass
