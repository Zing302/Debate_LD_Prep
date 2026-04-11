# DESIGN.md — LD Prep AI Design System

> Design tokens for the LD Prep AI debate dashboard.
> Reference this file in all Stitch prompts to enforce visual consistency.

---

## Brand

- **Name:** LD Prep AI
- **Tagline:** Debate Dashboard · National Circuit Ready
- **Icon:** ⚔ (sword — tactical, competitive)
- **Audience:** High school LD debaters (national circuit), ages 15–18
- **Design mood:** Pro tool, not student project. Dark, sharp, focused. Feels earned.

---

## Color Palette

| Token | Hex | Role |
|-------|-----|------|
| `--bg` | `#0f0f13` | Page background (Void Black) |
| `--surface-1` | `#13131a` | Sidebar, card bases (Ink Navy) |
| `--surface-2` | `#1a1a24` | Input fields, secondary cards (Deep Slate) |
| `--surface-3` | `#1e1e2e` | Hover states, section headers (Elevated) |
| `--accent` | `#6c63ff` | CTAs, active nav, focus rings (Electric Violet) |
| `--accent-dim` | `#4a4480` | Secondary buttons, re-run actions |
| `--accent-glow` | `rgba(108,99,255,0.15)` | Hover backgrounds, active rows |
| `--success` | `#2a8a4a` | Save confirmations (Emerald) |
| `--danger` | `#ff6b6b` | Errors only (Neon Red) |
| `--text-primary` | `#e8e8f0` | Main readable content (Ghost White) |
| `--text-secondary` | `#8888aa` | Subtitles, hints (Lavender Gray) |
| `--text-muted` | `#5a5a7a` | Labels, microcopy (Deep Mauve) |
| `--border` | `#1e1e2e` | Default borders (Dark Indigo) |
| `--border-active` | `#2a2a3a` | Hover/focus borders |

### Panel Accent Colors (per-feature identity)
| Panel | Tint | Border |
|-------|------|--------|
| Scout | `#1e1a2e` | `#3a2a5a` (violet) |
| Case Builder | `#1a1e2e` | `#2a3a5a` (blue-violet) |
| Strategy | `#1a2420` | `#2a4a3a` (teal) |
| Judge | `#22201a` | `#4a3a20` (amber) |
| Drill Coach | `#1a2020` | `#2a4040` (cyan) |

---

## Typography

- **Font:** `'Inter', system-ui, -apple-system, sans-serif`
- **Base:** 15px, 1.6 line-height
- **Smoothing:** `-webkit-font-smoothing: antialiased`

| Use | Size | Weight | Color | Treatment |
|-----|------|--------|-------|-----------|
| Page heading | 28px | 700 | `--text-primary` | — |
| Section heading | 18px | 600 | `--text-primary` | — |
| Body | 14–15px | 400 | `--text-primary` | — |
| Nav links | 13px | 500 | `--text-secondary` | — |
| Labels | 12px | 600 | `--text-muted` | ALL CAPS, 0.08em spacing |
| Microcopy | 10px | 400 | `--text-muted` | ALL CAPS, 0.1em spacing |
| Error text | 13px | 400 | `--danger` | — |

---

## Spacing & Shape

- **Border radius:** 8px buttons/inputs · 12px cards · 6px compact/sidebar elements
- **Button padding:** `10px 22px` (standard) · `7px 12px` (compact sidebar)
- **Touch targets:** 44×44px minimum on all interactive elements
- **Card padding:** 20px inner · 36px/40px page padding
- **Max content width:** 900px per panel

---

## Motion

- **Transitions:** `0.15s ease` on background, color, border-color, transform
- **Button press:** `scale(0.98)` on `:active`
- **No:** bounce, spring, spin loaders, entrance animations
- **Save pulse:** background flash `#2a8a4a` → revert after 2.5s

---

## Components

### Buttons
```
Primary:   bg #6c63ff · hover #574fd6 · white text · radius 8px · weight 600
Secondary: bg #1e1e2e · border #2a2a3a · text #b0b0c8 · hover bg #2a2a3a
Danger:    bg #3a1a1a · border #5a2a2a · text #ff6b6b
```

### Inputs / Textareas / Selects
```
bg: #1a1a24 · border: #2a2a3a · focus border: #6c63ff
radius: 8px · padding: 10px 14px · font-size: 14px
placeholder: #5a5a7a
```

### Segmented Controls (Aff/Neg, Side toggles)
```
Container: bg #1a1a24 · border #2a2a3a · radius 8px · padding 3px
Active pill: bg #6c63ff · white text · radius 6px
Inactive: text #7070a0 · hover bg #2a2a3a
```

### Nav Links (Sidebar)
```
Default:  color #7070a0 · border-left 3px solid transparent
Active:   color #c8c4ff · bg #1a1a2e · border-left 3px solid #6c63ff
Hover:    color #e8e8f0 · bg rgba(108,99,255,0.08)
```

### Streaming Output Card
```
border: 1px solid #2a2a3a · radius 12px · padding 20px
bg: transparent (inherits page bg)
Typing indicator: animated violet left-border pulse
```

### Error Messages
```
color #ff6b6b · font-size 13px · inline below field · margin-top 8px
```

---

## Scrollbars (WebKit)
```
width: 6px
track: #0f0f13
thumb: #2a2a3a (hover: #3a3a4a) · radius 3px
```

---

## Layout

```
┌─────────────────────────────────────────────────────┐
│  Sidebar (240px, sticky, 100vh, overflow-y: auto)   │
│  ├─ Brand lockup                                    │
│  ├─ Resolution textarea + Set Topic button          │
│  ├─ Divider                                         │
│  ├─ Nav (5 links)                                   │
│  └─ Footer microcopy                                │
├─────────────────────────────────────────────────────┤
│  Main (flex: 1, overflow-y: auto)                   │
│  └─ Panel (max-width 900px, pad 36px/40px)          │
│     ├─ H1 + subtitle                                │
│     ├─ Form controls                                │
│     └─ Streaming output / chat                      │
└─────────────────────────────────────────────────────┘
```

---

## Accessibility

- All interactive elements: visible focus ring (`2px solid #6c63ff, offset 2px`)
- Min contrast: WCAG AA (4.5:1) for all body text
- No hover-only affordances — everything keyboard-accessible
- Touch targets: 44×44px minimum
- Font floor: 12px readable content, 10px labels only
