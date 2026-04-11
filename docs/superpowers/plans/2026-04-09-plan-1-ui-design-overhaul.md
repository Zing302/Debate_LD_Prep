# UI Design Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the frontend visual layer — design system, shared components, sidebar, and all 5 existing panels — into a polished, differentiated UI matching elite debate tool standards.

**Architecture:** Pure frontend changes. Replace scattered inline JS style objects with CSS custom properties in `index.css`. Two new shared components (`PageHeader`, `SegmentedControl`) consumed by all panels. No new routes, no backend changes.

**Tech Stack:** React 18, Vite, react-router-dom, react-markdown, plain CSS (no Tailwind/framework)

---

## File Map

**Modified:**
- `frontend/src/index.css` — full design system (CSS vars, typography, buttons, inputs, animations)
- `frontend/src/components/Sidebar.jsx` — brand, topic pill, per-tool accent nav, status dots
- `frontend/src/components/StreamOutput.jsx` — toolbar, section styling, fade-in animation
- `frontend/src/components/ScoutPanel.jsx` — tab layout (Report / Weaknesses / Neg Blocks placeholder)
- `frontend/src/components/CaseBuilderPanel.jsx` — icon-style cards for debate style, gradient CTA
- `frontend/src/components/StrategyPanel.jsx` — PageHeader, context banner upgrade
- `frontend/src/components/JudgePanel.jsx` — PageHeader, textarea upgrade
- `frontend/src/components/DrillPanel.jsx` — difficulty segmented control, speech timer, mic ring animation

**Created:**
- `frontend/src/components/PageHeader.jsx` — shared heading component used by all panels
- `frontend/src/components/SegmentedControl.jsx` — shared Aff/Neg and other toggle groups

---

### Task 1: Design System — CSS Custom Properties

**Files:**
- Modify: `frontend/src/index.css` (full rewrite)

- [ ] **Step 1: Replace index.css with the new design system**

```css
/* ── Reset ─────────────────────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

/* ── Design Tokens ──────────────────────────────────────────────────────── */
:root {
  /* Backgrounds */
  --bg-base:        #09090e;
  --bg-surface:     #111118;
  --bg-elevated:    #18181f;
  --bg-hover:       #1e1e28;

  /* Borders */
  --border:         #22222e;
  --border-subtle:  #1a1a24;

  /* Accent palette — one per tool */
  --accent-violet:  #7c6fff;   /* Case Builder, primary CTA */
  --accent-cyan:    #22d3ee;   /* Scout */
  --accent-amber:   #f59e0b;   /* Strategy */
  --accent-gold:    #eab308;   /* Judge */
  --accent-red:     #f87171;   /* Drill */
  --accent-teal:    #2dd4bf;   /* Topic Analysis (Plan 2) */
  --accent-green:   #34d399;   /* success / saved */

  /* Text */
  --text-primary:   #f0f0f8;
  --text-secondary: #a0a0c0;
  --text-muted:     #5a5a7a;

  /* Spacing */
  --space-1: 4px;  --space-2: 8px;   --space-3: 12px;
  --space-4: 16px; --space-5: 20px;  --space-6: 24px;
  --space-8: 32px; --space-10: 40px;

  /* Radii */
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;

  /* Shadows */
  --shadow-glow-violet: 0 0 16px rgba(124,111,255,0.25);
  --shadow-lift:        0 4px 16px rgba(0,0,0,0.4);
}

/* ── Base ───────────────────────────────────────────────────────────────── */
body {
  background: var(--bg-base);
  color: var(--text-primary);
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
  font-size: 14px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

#root { display: flex; min-height: 100vh; width: 100%; }

/* ── Scrollbar ──────────────────────────────────────────────────────────── */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: var(--bg-base); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #2e2e3e; }

/* ── Typography ─────────────────────────────────────────────────────────── */
.text-xs  { font-size: 11px; }
.text-sm  { font-size: 13px; }
.text-base{ font-size: 14px; }
.text-lg  { font-size: 16px; }
.text-xl  { font-size: 20px; }
.text-2xl { font-size: 28px; font-weight: 800; }

/* ── Buttons ────────────────────────────────────────────────────────────── */
.btn-primary {
  background: linear-gradient(135deg, var(--accent-violet), #6c63ff);
  color: #fff;
  border: none;
  border-radius: var(--radius-md);
  padding: 10px 24px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: box-shadow 0.15s ease, transform 0.1s ease;
  letter-spacing: 0.02em;
}
.btn-primary:hover:not(:disabled) {
  box-shadow: var(--shadow-glow-violet), var(--shadow-lift);
  transform: translateY(-1px);
}
.btn-primary:active:not(:disabled) { transform: scale(0.98); }
.btn-primary:disabled { opacity: 0.45; cursor: not-allowed; }

.btn-secondary {
  background: var(--bg-elevated);
  color: var(--text-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 10px 22px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}
.btn-secondary:hover:not(:disabled) {
  background: var(--bg-hover);
  color: var(--text-primary);
}
.btn-secondary:disabled { opacity: 0.4; cursor: not-allowed; }

.btn-ghost {
  background: transparent;
  color: var(--text-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 6px 14px;
  font-size: 12px;
  cursor: pointer;
  transition: color 0.15s, border-color 0.15s;
}
.btn-ghost:hover:not(:disabled) {
  color: var(--text-primary);
  border-color: #3a3a5a;
}

/* ── Inputs ─────────────────────────────────────────────────────────────── */
input, textarea, select {
  background: var(--bg-elevated);
  border: 1px solid var(--border);
  color: var(--text-primary);
  border-radius: var(--radius-md);
  padding: 10px 14px;
  font-size: 14px;
  font-family: inherit;
  outline: none;
  transition: border-color 0.15s, box-shadow 0.15s;
}
input:focus, textarea:focus, select:focus {
  border-color: var(--accent-violet);
  box-shadow: 0 0 0 3px rgba(124,111,255,0.12);
}
input::placeholder, textarea::placeholder { color: var(--text-muted); }
select option { background: var(--bg-elevated); color: var(--text-primary); }

label {
  display: block;
  font-size: 11px;
  font-weight: 700;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.09em;
  margin-bottom: var(--space-2);
}

.field { display: flex; flex-direction: column; }
.error-text { color: var(--accent-red); font-size: 13px; margin-top: var(--space-2); }

/* ── Animations ─────────────────────────────────────────────────────────── */
@keyframes blink   { 0%,100%{opacity:1} 50%{opacity:0} }
@keyframes pulse   { 0%,100%{opacity:1} 50%{opacity:0.5} }
@keyframes shimmer {
  0%   { background-position: -600px 0; }
  100% { background-position:  600px 0; }
}
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(6px); }
  to   { opacity: 1; transform: translateY(0); }
}
@keyframes micRing {
  0%   { box-shadow: 0 0 0 0px rgba(248,113,113,0.5); }
  100% { box-shadow: 0 0 0 10px rgba(248,113,113,0); }
}

.fade-in { animation: fadeIn 0.2s ease forwards; }

.skeleton {
  background: linear-gradient(90deg, var(--bg-elevated) 25%, var(--bg-hover) 50%, var(--bg-elevated) 75%);
  background-size: 600px 100%;
  animation: shimmer 1.4s infinite linear;
  border-radius: var(--radius-sm);
}
```

- [ ] **Step 2: Verify dev server still compiles**

```bash
cd frontend && npm run dev
```
Expected: No errors in terminal, app loads at http://localhost:5173

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/index.css
git commit -m "feat: design system — CSS custom properties, new palette, animations"
```

---

### Task 2: PageHeader Shared Component

**Files:**
- Create: `frontend/src/components/PageHeader.jsx`

- [ ] **Step 1: Create PageHeader.jsx**

```jsx
import React from 'react';

/**
 * PageHeader — consistent heading used by every panel.
 * accentColor: one of the CSS var values, e.g. 'var(--accent-cyan)'
 */
export default function PageHeader({ icon, title, subtitle, accentColor = 'var(--accent-violet)' }) {
  return (
    <div style={styles.header}>
      <div style={{ ...styles.accentBar, background: accentColor }} />
      <div style={styles.inner}>
        <div style={styles.iconTitle}>
          <span style={{ ...styles.icon, color: accentColor }}>{icon}</span>
          <h1 style={styles.title}>{title}</h1>
        </div>
        {subtitle && <p style={styles.subtitle}>{subtitle}</p>}
      </div>
    </div>
  );
}

const styles = {
  header: {
    display: 'flex',
    alignItems: 'stretch',
    marginBottom: 28,
    borderRadius: 'var(--radius-lg)',
    overflow: 'hidden',
    background: 'var(--bg-surface)',
    border: '1px solid var(--border)',
  },
  accentBar: {
    width: 4,
    flexShrink: 0,
  },
  inner: {
    padding: '18px 20px',
    display: 'flex',
    flexDirection: 'column',
    gap: 4,
  },
  iconTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
  },
  icon: {
    fontSize: 22,
    lineHeight: 1,
  },
  title: {
    fontSize: 22,
    fontWeight: 800,
    color: 'var(--text-primary)',
    letterSpacing: '-0.01em',
  },
  subtitle: {
    fontSize: 13,
    color: 'var(--text-muted)',
    lineHeight: 1.5,
    paddingLeft: 32,
  },
};
```

- [ ] **Step 2: Verify it renders (no test needed — visual component, will be exercised by panel tasks)**

```bash
cd frontend && npm run lint
```
Expected: No lint errors.

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/PageHeader.jsx
git commit -m "feat: PageHeader shared component with accent bar"
```

---

### Task 3: SegmentedControl Shared Component

**Files:**
- Create: `frontend/src/components/SegmentedControl.jsx`

- [ ] **Step 1: Create SegmentedControl.jsx**

```jsx
import React from 'react';

/**
 * SegmentedControl — replaces all toggle-button rows.
 * options: [{ value, label }]
 * value: currently selected value
 * onChange: (newValue) => void
 * accentColor: CSS var string, e.g. 'var(--accent-violet)'
 * disabled: bool
 */
export default function SegmentedControl({ options, value, onChange, accentColor = 'var(--accent-violet)', disabled = false }) {
  return (
    <div style={styles.container}>
      {options.map(opt => {
        const active = opt.value === value;
        return (
          <button
            key={opt.value}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt.value)}
            style={{
              ...styles.btn,
              ...(active ? {
                background: accentColor,
                color: '#fff',
                borderColor: accentColor,
                boxShadow: `0 0 12px rgba(124,111,255,0.3)`,
              } : {}),
            }}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}

const styles = {
  container: {
    display: 'flex',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-md)',
    overflow: 'hidden',
    width: 'fit-content',
  },
  btn: {
    background: 'var(--bg-elevated)',
    color: 'var(--text-muted)',
    border: 'none',
    borderRight: '1px solid var(--border)',
    padding: '9px 22px',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'all 0.15s',
    outline: 'none',
    lastChild: { borderRight: 'none' },
  },
};
```

- [ ] **Step 2: Verify lint passes**

```bash
cd frontend && npm run lint
```

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/SegmentedControl.jsx
git commit -m "feat: SegmentedControl shared component"
```

---

### Task 4: Sidebar Redesign

**Files:**
- Modify: `frontend/src/components/Sidebar.jsx`

- [ ] **Step 1: Replace Sidebar.jsx with redesigned version**

```jsx
import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';

const NAV_LINKS = [
  { to: '/scout',          label: 'Scout',         icon: '⬡', accent: 'var(--accent-cyan)' },
  { to: '/build-case',     label: 'Case Builder',  icon: '◈', accent: 'var(--accent-violet)' },
  { to: '/strategy',       label: 'Strategy',      icon: '◎', accent: 'var(--accent-amber)' },
  { to: '/judge',          label: 'Judge',         icon: '◉', accent: 'var(--accent-gold)' },
  { to: '/drill',          label: 'Drill Coach',   icon: '◆', accent: 'var(--accent-red)' },
];

export default function Sidebar() {
  const [resolution, setResolution] = useState('');
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [topicSaved, setTopicSaved] = useState(false);
  const [topicError, setTopicError] = useState('');
  const [session, setSession] = useState(null);

  // Load session state for status dots
  useEffect(() => {
    fetch('/api/session')
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (data) {
          setSession(data);
          if (data.topic?.resolution) setResolution(data.topic.resolution);
        }
      })
      .catch(() => {});
  }, [topicSaved]);

  async function handleSetTopic(e) {
    e.preventDefault();
    if (!draft.trim()) return;
    setTopicError('');
    setTopicSaved(false);
    try {
      const res = await fetch('/api/topic', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resolution: draft.trim() }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setResolution(draft.trim());
      setTopicSaved(true);
      setEditing(false);
      setTimeout(() => setTopicSaved(false), 2500);
    } catch {
      setTopicError('Failed to set topic');
    }
  }

  const topicSet = !!resolution;
  const opponentScouted = !!session?.opponent?.name;
  const judgeLoaded = !!session?.judge?.name;

  return (
    <aside style={styles.sidebar}>
      {/* Brand */}
      <div style={styles.brand}>
        <div style={styles.brandIconWrap}>
          <span style={styles.brandIcon}>⚔</span>
        </div>
        <div>
          <div style={styles.brandTitle}>LD Prep AI</div>
          <div style={styles.brandSub}>National Circuit</div>
        </div>
      </div>

      {/* Resolution */}
      <div style={styles.topicSection}>
        <div style={styles.topicLabelRow}>
          <span style={styles.topicLabel}>Resolution</span>
          {topicSet && !editing && (
            <button onClick={() => { setDraft(resolution); setEditing(true); }} style={styles.editBtn}>
              Edit
            </button>
          )}
        </div>

        {(!topicSet || editing) ? (
          <form onSubmit={handleSetTopic} style={styles.topicForm}>
            <textarea
              value={draft}
              onChange={e => setDraft(e.target.value)}
              placeholder="Paste the resolution…"
              rows={3}
              style={styles.topicInput}
              autoFocus={editing}
            />
            <div style={styles.topicBtnRow}>
              <button type="submit" style={topicSaved ? styles.topicBtnSaved : styles.topicBtn}>
                {topicSaved ? '✓ Saved' : 'Set Topic'}
              </button>
              {editing && (
                <button type="button" onClick={() => setEditing(false)} style={styles.cancelBtn}>
                  Cancel
                </button>
              )}
            </div>
            {topicError && <div style={styles.topicError}>{topicError}</div>}
          </form>
        ) : (
          <div style={styles.topicPill}>
            <span style={styles.topicPillDot} />
            <span style={styles.topicPillText} title={resolution}>
              {resolution.length > 68 ? resolution.slice(0, 68) + '…' : resolution}
            </span>
          </div>
        )}
      </div>

      <div style={styles.divider} />

      {/* Navigation */}
      <nav style={styles.nav}>
        {NAV_LINKS.map(({ to, label, icon, accent }) => (
          <NavLink
            key={to}
            to={to}
            style={({ isActive }) => ({
              ...styles.navLink,
              ...(isActive ? { ...styles.navLinkActive, borderLeftColor: accent } : {}),
            })}
          >
            {({ isActive }) => (
              <>
                <span style={{
                  ...styles.navIcon,
                  color: isActive ? accent : 'var(--text-muted)',
                  filter: isActive ? `drop-shadow(0 0 6px ${accent})` : 'none',
                  transition: 'color 0.15s, filter 0.15s',
                }}>
                  {icon}
                </span>
                <span style={{ color: isActive ? 'var(--text-primary)' : 'var(--text-muted)' }}>
                  {label}
                </span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Status dots */}
      <div style={styles.footer}>
        <StatusDot on={topicSet}       label="Topic set" />
        <StatusDot on={opponentScouted} label="Opponent scouted" />
        <StatusDot on={judgeLoaded}    label="Judge loaded" />
      </div>
    </aside>
  );
}

function StatusDot({ on, label }) {
  return (
    <div style={styles.statusRow}>
      <span style={{ ...styles.dot, background: on ? 'var(--accent-green)' : 'var(--border)' }} />
      <span style={{ ...styles.statusLabel, color: on ? 'var(--text-muted)' : '#3a3a5a' }}>{label}</span>
    </div>
  );
}

const styles = {
  sidebar: {
    width: 248,
    minWidth: 248,
    background: '#0d0d13',
    borderRight: '1px solid var(--border-subtle)',
    display: 'flex',
    flexDirection: 'column',
    height: '100vh',
    position: 'sticky',
    top: 0,
    overflowY: 'auto',
  },
  brand: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '20px 16px 16px',
    borderBottom: '1px solid var(--border-subtle)',
  },
  brandIconWrap: {
    width: 36,
    height: 36,
    borderRadius: 10,
    background: 'linear-gradient(135deg, #3a2fff, #7c6fff)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
    boxShadow: '0 0 12px rgba(124,111,255,0.3)',
  },
  brandIcon: { fontSize: 18, color: '#fff' },
  brandTitle: { fontSize: 14, fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '0.01em' },
  brandSub: { fontSize: 10, color: 'var(--text-muted)', letterSpacing: '0.08em', textTransform: 'uppercase', marginTop: 1 },
  topicSection: { padding: '14px 14px 10px' },
  topicLabelRow: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 },
  topicLabel: { fontSize: 10, fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.09em' },
  editBtn: { fontSize: 11, color: 'var(--accent-violet)', background: 'transparent', border: 'none', cursor: 'pointer', padding: 0 },
  topicForm: { display: 'flex', flexDirection: 'column', gap: 6 },
  topicInput: {
    background: 'var(--bg-base)',
    border: '1px solid var(--border)',
    color: 'var(--text-primary)',
    borderRadius: 'var(--radius-sm)',
    padding: '8px 10px',
    fontSize: 12,
    fontFamily: 'inherit',
    resize: 'vertical',
    outline: 'none',
    lineHeight: 1.5,
    transition: 'border-color 0.15s',
  },
  topicBtnRow: { display: 'flex', gap: 6 },
  topicBtn: {
    flex: 1,
    background: 'var(--accent-violet)',
    color: '#fff',
    border: 'none',
    borderRadius: 'var(--radius-sm)',
    padding: '7px 10px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
  },
  topicBtnSaved: {
    flex: 1,
    background: 'var(--accent-green)',
    color: '#fff',
    border: 'none',
    borderRadius: 'var(--radius-sm)',
    padding: '7px 10px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'default',
  },
  cancelBtn: {
    background: 'transparent',
    color: 'var(--text-muted)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-sm)',
    padding: '7px 10px',
    fontSize: 12,
    cursor: 'pointer',
  },
  topicError: { color: 'var(--accent-red)', fontSize: 11 },
  topicPill: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: 7,
    background: 'var(--bg-elevated)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-sm)',
    padding: '8px 10px',
  },
  topicPillDot: {
    width: 6,
    height: 6,
    borderRadius: '50%',
    background: 'var(--accent-green)',
    marginTop: 4,
    flexShrink: 0,
    boxShadow: '0 0 6px var(--accent-green)',
  },
  topicPillText: { fontSize: 11, color: 'var(--text-secondary)', lineHeight: 1.5 },
  divider: { height: 1, background: 'var(--border-subtle)', margin: '0 12px' },
  nav: { display: 'flex', flexDirection: 'column', padding: '8px 0', flex: 1 },
  navLink: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '10px 16px',
    textDecoration: 'none',
    fontSize: 13,
    fontWeight: 500,
    borderLeft: '3px solid transparent',
    transition: 'background 0.15s',
  },
  navLinkActive: { background: 'var(--bg-elevated)' },
  navIcon: { fontSize: 16, width: 22, textAlign: 'center', lineHeight: 1 },
  footer: { padding: '12px 16px', borderTop: '1px solid var(--border-subtle)', display: 'flex', flexDirection: 'column', gap: 6 },
  statusRow: { display: 'flex', alignItems: 'center', gap: 7 },
  dot: { width: 6, height: 6, borderRadius: '50%', flexShrink: 0 },
  statusLabel: { fontSize: 10, textTransform: 'uppercase', letterSpacing: '0.07em' },
};
```

- [ ] **Step 2: Verify sidebar renders, topic pill appears after setting topic**

```bash
cd frontend && npm run dev
# Open http://localhost:5173, paste a resolution and click Set Topic
# Confirm it collapses to the green-dot pill
```

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/Sidebar.jsx
git commit -m "feat: sidebar redesign — brand lockup, topic pill, per-tool accent nav, status dots"
```

---

### Task 5: StreamOutput Upgrade

**Files:**
- Modify: `frontend/src/components/StreamOutput.jsx`

- [ ] **Step 1: Replace StreamOutput.jsx**

```jsx
import React, { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';

export default function StreamOutput({ content, isStreaming, accentColor = 'var(--accent-violet)' }) {
  const bottomRef = useRef(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [content]);

  if (!content && !isStreaming) return null;

  const wordCount = content ? content.trim().split(/\s+/).filter(Boolean).length : 0;

  function handleCopy() {
    if (!content) return;
    navigator.clipboard.writeText(content).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  return (
    <div style={styles.card} className="fade-in">
      {/* Toolbar */}
      <div style={styles.toolbar}>
        <span style={{ ...styles.streamBadge, color: isStreaming ? accentColor : 'var(--text-muted)' }}>
          {isStreaming ? (
            <><span style={{ ...styles.streamDot, background: accentColor }} /> Generating…</>
          ) : (
            `${wordCount} words`
          )}
        </span>
        <button
          onClick={handleCopy}
          disabled={!content || isStreaming}
          style={styles.copyBtn}
          title="Copy to clipboard"
        >
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>

      {/* Content */}
      <div style={styles.content}>
        <ReactMarkdown
          components={{
            h1: ({ children }) => <h1 style={styles.h1}>{children}</h1>,
            h2: ({ children }) => <h2 style={{ ...styles.h2, borderLeftColor: accentColor }}>{children}</h2>,
            h3: ({ children }) => <h3 style={styles.h3}>{children}</h3>,
            strong: ({ children }) => <strong style={{ ...styles.strong, color: accentColor }}>{children}</strong>,
            em: ({ children }) => <em style={{ color: 'var(--text-secondary)' }}>{children}</em>,
            p: ({ children }) => <p style={styles.p}>{children}</p>,
            li: ({ children }) => <li style={styles.li}>{children}</li>,
            ul: ({ children }) => <ul style={styles.ul}>{children}</ul>,
            ol: ({ children }) => <ol style={styles.ol}>{children}</ol>,
            hr: () => <hr style={styles.hr} />,
            code: ({ children }) => <code style={styles.code}>{children}</code>,
          }}
        >
          {content || ''}
        </ReactMarkdown>
        {isStreaming && <span style={styles.cursor}>▋</span>}
      </div>
      <div ref={bottomRef} />
    </div>
  );
}

const styles = {
  card: {
    background: 'var(--bg-surface)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-lg)',
    marginTop: 20,
    maxHeight: '72vh',
    overflowY: 'auto',
    display: 'flex',
    flexDirection: 'column',
  },
  toolbar: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '10px 20px',
    borderBottom: '1px solid var(--border-subtle)',
    background: 'var(--bg-elevated)',
    borderRadius: 'var(--radius-lg) var(--radius-lg) 0 0',
    position: 'sticky',
    top: 0,
    zIndex: 1,
  },
  streamBadge: {
    fontSize: 11,
    fontWeight: 700,
    letterSpacing: '0.06em',
    textTransform: 'uppercase',
    display: 'flex',
    alignItems: 'center',
    gap: 6,
  },
  streamDot: {
    width: 7,
    height: 7,
    borderRadius: '50%',
    display: 'inline-block',
    animation: 'pulse 1s ease-in-out infinite',
  },
  copyBtn: {
    background: 'transparent',
    color: 'var(--text-muted)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-sm)',
    padding: '4px 12px',
    fontSize: 11,
    cursor: 'pointer',
    transition: 'color 0.15s, border-color 0.15s',
    fontWeight: 600,
  },
  content: {
    padding: '20px 24px',
    color: 'var(--text-primary)',
    fontSize: 14,
    lineHeight: 1.85,
  },
  h1: { color: '#fff', fontSize: 18, fontWeight: 800, marginBottom: 12, marginTop: 20 },
  h2: {
    color: 'var(--text-primary)',
    fontSize: 15,
    fontWeight: 700,
    marginBottom: 8,
    marginTop: 20,
    paddingLeft: 10,
    borderLeft: '3px solid',
  },
  h3: { color: 'var(--text-secondary)', fontSize: 14, fontWeight: 600, marginBottom: 6, marginTop: 14 },
  strong: { fontWeight: 700 },
  p: { marginBottom: 10 },
  li: { marginBottom: 4, marginLeft: 8 },
  ul: { paddingLeft: 20, marginBottom: 10 },
  ol: { paddingLeft: 20, marginBottom: 10 },
  hr: { border: 'none', borderTop: '1px solid var(--border)', margin: '16px 0' },
  code: { background: 'var(--bg-base)', color: 'var(--accent-violet)', padding: '2px 6px', borderRadius: 4, fontSize: 13 },
  cursor: { display: 'inline-block', color: 'var(--accent-violet)', animation: 'blink 1s step-end infinite', marginLeft: 1, fontWeight: 'bold' },
};
```

- [ ] **Step 2: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/StreamOutput.jsx
git commit -m "feat: StreamOutput — toolbar, word count, copy button, accent h2 borders, fade-in"
```

---

### Task 6: Scout Panel Redesign (Tab Layout)

**Files:**
- Modify: `frontend/src/components/ScoutPanel.jsx`

- [ ] **Step 1: Replace ScoutPanel.jsx with tabbed layout**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';

const TABS = ['Report', 'Weaknesses'];

export default function ScoutPanel() {
  const [name, setName] = useState('');
  const [school, setSchool] = useState('');
  const [activeTab, setActiveTab] = useState('Report');

  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [scoutDone, setScoutDone] = useState(false);
  const [error, setError] = useState('');

  const [povOutput, setPovOutput] = useState('');
  const [isPovStreaming, setIsPovStreaming] = useState(false);
  const [povError, setPovError] = useState('');

  async function handleScout(e) {
    e.preventDefault();
    if (!name.trim()) { setError('Debater name is required.'); return; }
    setError(''); setOutput(''); setPovOutput(''); setPovError('');
    setScoutDone(false); setIsStreaming(true); setActiveTab('Report');
    try {
      await streamPost('/api/scout', { name: name.trim(), school: school.trim() },
        chunk => setOutput(p => p + chunk),
        () => { setIsStreaming(false); setScoutDone(true); },
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  async function handleScoutPov() {
    setPovError(''); setPovOutput(''); setIsPovStreaming(true); setActiveTab('Weaknesses');
    try {
      await streamPost('/api/scout/pov', { name: name.trim(), school: school.trim() },
        chunk => setPovOutput(p => p + chunk),
        () => setIsPovStreaming(false),
      );
    } catch (err) { setPovError('Stream failed: ' + err.message); setIsPovStreaming(false); }
  }

  const anyStreaming = isStreaming || isPovStreaming;

  return (
    <div style={styles.page}>
      <PageHeader
        icon="⬡"
        title="Opponent Scout"
        subtitle="Look up an opponent's disclosure record and generate a strategic scouting report."
        accentColor="var(--accent-cyan)"
      />

      <form onSubmit={handleScout} style={styles.form}>
        <div style={styles.row}>
          <div className="field" style={styles.fieldWide}>
            <label>Debater Name</label>
            <input type="text" value={name} onChange={e => setName(e.target.value)}
              placeholder="e.g. Alex Johnson" disabled={anyStreaming} />
          </div>
          <div className="field" style={styles.fieldWide}>
            <label>School (optional)</label>
            <input type="text" value={school} onChange={e => setSchool(e.target.value)}
              placeholder="e.g. Strake Jesuit" disabled={anyStreaming} />
          </div>
        </div>
        {error && <div className="error-text">{error}</div>}
        <div style={styles.btnRow}>
          <button type="submit" className="btn-primary" disabled={anyStreaming} style={styles.btn}>
            {isStreaming ? 'Scouting…' : 'Scout Opponent'}
          </button>
          {scoutDone && (
            <button type="button" className="btn-secondary" onClick={handleScoutPov}
              disabled={anyStreaming} style={styles.btn}>
              {isPovStreaming ? 'Analyzing…' : (povOutput ? 'Re-analyze Weaknesses' : 'Scout Weaknesses')}
            </button>
          )}
        </div>
      </form>

      {/* Tabs — only shown once we have content */}
      {(output || povOutput || anyStreaming) && (
        <>
          <div style={styles.tabs}>
            {TABS.map(tab => {
              const hasContent = tab === 'Report' ? !!output : !!povOutput;
              return (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  style={{
                    ...styles.tab,
                    ...(activeTab === tab ? styles.tabActive : {}),
                    opacity: hasContent || (tab === 'Report' && isStreaming) || (tab === 'Weaknesses' && isPovStreaming) ? 1 : 0.4,
                  }}
                >
                  {tab}
                  {hasContent && <span style={styles.tabDot} />}
                </button>
              );
            })}
          </div>

          {activeTab === 'Report' && (
            <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-cyan)" />
          )}
          {activeTab === 'Weaknesses' && (
            <>
              {povError && <div className="error-text" style={{ marginTop: 12 }}>{povError}</div>}
              <StreamOutput content={povOutput} isStreaming={isPovStreaming} accentColor="var(--accent-cyan)" />
            </>
          )}
        </>
      )}
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16, marginBottom: 8 },
  row: { display: 'flex', gap: 16, flexWrap: 'wrap' },
  fieldWide: { flex: 1, minWidth: 200 },
  btnRow: { display: 'flex', gap: 10, flexWrap: 'wrap' },
  btn: { minWidth: 160 },
  tabs: {
    display: 'flex',
    gap: 2,
    marginTop: 16,
    borderBottom: '1px solid var(--border)',
    paddingBottom: 0,
  },
  tab: {
    background: 'transparent',
    color: 'var(--text-muted)',
    border: 'none',
    borderBottom: '2px solid transparent',
    padding: '8px 18px',
    fontSize: 13,
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'color 0.15s, border-color 0.15s',
    position: 'relative',
    display: 'flex',
    alignItems: 'center',
    gap: 6,
    marginBottom: -1,
  },
  tabActive: {
    color: 'var(--accent-cyan)',
    borderBottomColor: 'var(--accent-cyan)',
  },
  tabDot: {
    width: 5,
    height: 5,
    borderRadius: '50%',
    background: 'var(--accent-cyan)',
    display: 'inline-block',
  },
};
```

- [ ] **Step 2: Verify Scout panel renders with tabs and cyan accent**

```bash
cd frontend && npm run dev
# Navigate to /scout — confirm PageHeader with cyan bar, Scout Weaknesses button appears after scouting
```

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/ScoutPanel.jsx
git commit -m "feat: ScoutPanel — PageHeader, tab layout (Report/Weaknesses), cyan accent"
```

---

### Task 7: Case Builder Panel Redesign

**Files:**
- Modify: `frontend/src/components/CaseBuilderPanel.jsx`

- [ ] **Step 1: Replace CaseBuilderPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const STYLES = [
  { value: 'philosophy',  label: '⚗ Philosophy',  desc: 'Framework-heavy, Kant/Util' },
  { value: 'larp',        label: '⚙ LARP',         desc: 'Policy-style, plan + advantages' },
  { value: 'tricks',      label: '⚡ Tricks',       desc: 'A-priori, short-circuit' },
  { value: 'kritik',      label: '◈ Kritik',        desc: 'K framework as offense' },
  { value: 'theory',      label: '⚖ Theory',        desc: 'Procedural shells' },
  { value: 'traditional', label: '◎ Traditional',   desc: 'Value/criterion, clean' },
];

const JUDGE_TYPES = [
  { value: '',            label: 'Any judge' },
  { value: 'lay',         label: 'Lay' },
  { value: 'flow',        label: 'Flow' },
  { value: 'progressive', label: 'Progressive' },
  { value: 'traditional', label: 'Traditional' },
  { value: 'flay',        label: 'Flay' },
];

const SIDE_OPTIONS = [{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }];

export default function CaseBuilderPanel() {
  const [side, setSide] = useState('Aff');
  const [style, setStyle] = useState('philosophy');
  const [judgeType, setJudgeType] = useState('');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleBuild(e) {
    e.preventDefault();
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/build-case', { side, style, judge_type: judgeType || null },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  const selectedStyleObj = STYLES.find(s => s.value === style);

  return (
    <div style={styles.page}>
      <PageHeader
        icon="◈"
        title="Case Builder"
        subtitle="Generate a complete, competition-ready LD case tailored to your side, style, and judge."
        accentColor="var(--accent-violet)"
      />

      <form onSubmit={handleBuild} style={styles.form}>
        {/* Side */}
        <div className="field">
          <label>Side</label>
          <SegmentedControl
            options={SIDE_OPTIONS}
            value={side}
            onChange={setSide}
            accentColor="var(--accent-violet)"
            disabled={isStreaming}
          />
        </div>

        {/* Style cards */}
        <div className="field">
          <label>Debate Style</label>
          <div style={styles.styleGrid}>
            {STYLES.map(s => (
              <button
                key={s.value}
                type="button"
                disabled={isStreaming}
                onClick={() => setStyle(s.value)}
                style={{
                  ...styles.styleCard,
                  ...(style === s.value ? styles.styleCardActive : {}),
                }}
              >
                <span style={styles.styleLabel}>{s.label}</span>
                <span style={styles.styleDesc}>{s.desc}</span>
              </button>
            ))}
          </div>
        </div>

        {/* Judge type */}
        <div className="field" style={{ maxWidth: 280 }}>
          <label>Judge Type (optional)</label>
          <select value={judgeType} onChange={e => setJudgeType(e.target.value)} disabled={isStreaming}>
            {JUDGE_TYPES.map(({ value, label }) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button type="submit" className="btn-primary" disabled={isStreaming} style={styles.btn}>
          {isStreaming
            ? `Building ${selectedStyleObj?.label ?? ''} Case…`
            : `Build ${side} Case`}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-violet)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 20 },
  styleGrid: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8, marginTop: 2 },
  styleCard: {
    background: 'var(--bg-elevated)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-md)',
    padding: '10px 12px',
    cursor: 'pointer',
    display: 'flex',
    flexDirection: 'column',
    gap: 3,
    textAlign: 'left',
    transition: 'border-color 0.15s, background 0.15s',
  },
  styleCardActive: {
    background: 'rgba(124,111,255,0.1)',
    borderColor: 'var(--accent-violet)',
    boxShadow: '0 0 0 1px var(--accent-violet)',
  },
  styleLabel: { fontSize: 13, fontWeight: 700, color: 'var(--text-primary)' },
  styleDesc: { fontSize: 11, color: 'var(--text-muted)' },
  btn: { alignSelf: 'flex-start', minWidth: 180 },
};
```

- [ ] **Step 2: Verify style grid and SegmentedControl render**

```bash
cd frontend && npm run dev
# Navigate to /build-case — confirm 6 style cards, Aff/Neg segmented control
```

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/CaseBuilderPanel.jsx
git commit -m "feat: CaseBuilderPanel — style card grid, SegmentedControl, PageHeader"
```

---

### Task 8: Strategy + Judge Panels Touch-up

**Files:**
- Modify: `frontend/src/components/StrategyPanel.jsx`
- Modify: `frontend/src/components/JudgePanel.jsx`

- [ ] **Step 1: Update StrategyPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const SIDE_OPTIONS = [{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }];

export default function StrategyPanel() {
  const [side, setSide] = useState('Aff');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleStrategy(e) {
    e.preventDefault();
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/strategy', { side },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="◎"
        title="Strategy Advisor"
        subtitle="Get a concrete, data-driven game plan based on your scouted opponent, judge, and topic."
        accentColor="var(--accent-amber)"
      />

      <form onSubmit={handleStrategy} style={styles.form}>
        <div className="field">
          <label>Your Side</label>
          <SegmentedControl options={SIDE_OPTIONS} value={side} onChange={setSide}
            accentColor="var(--accent-amber)" disabled={isStreaming} />
        </div>

        <div style={styles.contextNote}>
          <span style={styles.infoIcon}>ℹ</span>
          Strategy uses your scouted opponent, set judge, and topic. Set those first for best results.
        </div>

        {error && <div className="error-text">{error}</div>}

        <button type="submit" className="btn-primary" disabled={isStreaming} style={{
          ...styles.btn,
          background: 'linear-gradient(135deg, var(--accent-amber), #d97706)',
        }}>
          {isStreaming ? 'Generating Strategy…' : 'Get Strategy'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-amber)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16 },
  contextNote: {
    display: 'flex', alignItems: 'flex-start', gap: 8,
    background: 'rgba(245,158,11,0.07)',
    border: '1px solid rgba(245,158,11,0.2)',
    borderRadius: 'var(--radius-md)',
    padding: '10px 14px', fontSize: 13, color: 'var(--text-secondary)', lineHeight: 1.5,
  },
  infoIcon: { color: 'var(--accent-amber)', fontStyle: 'normal', fontWeight: 700, flexShrink: 0, marginTop: 1 },
  btn: { alignSelf: 'flex-start', minWidth: 180 },
};
```

- [ ] **Step 2: Update JudgePanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';

export default function JudgePanel() {
  const [paradigmText, setParadigmText] = useState('');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleAnalyze(e) {
    e.preventDefault();
    if (!paradigmText.trim()) { setError("Please paste the judge's paradigm text."); return; }
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/judge', { paradigm_text: paradigmText.trim() },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="◉"
        title="Judge Adaptation"
        subtitle="Paste your judge's Tabroom paradigm — get classification, speed recs, and a ballot-winning strategy."
        accentColor="var(--accent-gold)"
      />

      <form onSubmit={handleAnalyze} style={styles.form}>
        <div className="field">
          <label>Judge Paradigm Text</label>
          <textarea
            value={paradigmText}
            onChange={e => setParadigmText(e.target.value)}
            placeholder="Paste the judge's full paradigm here…"
            rows={10}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>
        {error && <div className="error-text">{error}</div>}
        <button type="submit" className="btn-primary" disabled={isStreaming} style={{
          ...styles.btn,
          background: 'linear-gradient(135deg, var(--accent-gold), #ca8a04)',
        }}>
          {isStreaming ? 'Analyzing…' : 'Analyze Judge'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-gold)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16 },
  textarea: { width: '100%', resize: 'vertical', minHeight: 180 },
  btn: { alignSelf: 'flex-start', minWidth: 160 },
};
```

- [ ] **Step 3: Commit both**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/StrategyPanel.jsx frontend/src/components/JudgePanel.jsx
git commit -m "feat: Strategy + Judge panels — PageHeader, SegmentedControl, per-tool accent colors"
```

---

### Task 9: Drill Panel Upgrade (Timer + Difficulty + Mic Animation)

**Files:**
- Modify: `frontend/src/components/DrillPanel.jsx`

- [ ] **Step 1: Add speech timer and difficulty mode to DrillPanel.jsx**

The key additions to the existing DrillPanel:
1. Add `difficulty` state (`'standard'` default) with SegmentedControl
2. Add elapsed timer — starts when drill starts, counts up each second
3. Pass `difficulty` to `/api/drill/start`
4. Replace `micBtnActive` CSS with the `micRing` keyframe animation from `index.css`

Replace the top of the component (through the style object) with:

```jsx
import React, { useState, useRef, useEffect, useCallback } from 'react';
import { streamPost } from '../hooks/useStream';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const DRILL_TYPES = [
  { value: 'cx',       label: 'CX Drill' },
  { value: 'rebuttal', label: 'Rebuttal Drill' },
];
const SIDES = [{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }];
const DIFFICULTIES = [
  { value: 'easy',       label: 'Easy' },
  { value: 'standard',   label: 'Standard' },
  { value: 'aggressive', label: 'Aggressive' },
];

function stripMarkdown(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '$1').replace(/\*(.+?)\*/g, '$1')
    .replace(/#{1,6}\s+/g, '').replace(/`{1,3}[^`]*`{1,3}/g, '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/^\s*[-*+]\s+/gm, '')
    .replace(/^\s*\d+\.\s+/gm, '').replace(/_{1,2}(.+?)_{1,2}/g, '$1')
    .replace(/~~(.+?)~~/g, '$1').trim();
}

function selectVoice(voices) {
  const preferred = ['Samantha','Karen','Daniel','Google US English','Microsoft David','Microsoft Mark','Alex'];
  for (const name of preferred) { const m = voices.find(v => v.name === name); if (m) return m; }
  return voices.find(v => v.lang === 'en-US') || voices.find(v => v.lang.startsWith('en')) || voices[0] || null;
}

const SpeechRecognitionAPI = typeof window !== 'undefined'
  ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;

function Message({ role, content, isStreaming }) {
  const isCoach = role === 'coach';
  return (
    <div style={{ ...styles.message, ...(isCoach ? styles.messageCoach : styles.messageUser) }}>
      <div style={{ ...styles.messageLabel, color: isCoach ? 'var(--accent-red)' : 'var(--text-muted)' }}>
        {isCoach ? 'DRILL COACH' : 'YOU'}
      </div>
      <div style={styles.messageBody}>
        {content}
        {isStreaming && <span style={styles.cursor}>▋</span>}
      </div>
    </div>
  );
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60).toString().padStart(2, '0');
  const s = (seconds % 60).toString().padStart(2, '0');
  return `${m}:${s}`;
}

export default function DrillPanel() {
  const [drillType, setDrillType] = useState('cx');
  const [side, setSide] = useState('Aff');
  const [difficulty, setDifficulty] = useState('standard');
  const [drillStarted, setDrillStarted] = useState(false);
  const [messages, setMessages] = useState([]);
  const [userInput, setUserInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [isListening, setIsListening] = useState(false);
  const [elapsed, setElapsed] = useState(0);

  const recognitionRef = useRef(null);
  const pendingTranscriptRef = useRef('');
  const bottomRef = useRef(null);
  const lastCoachTextRef = useRef('');
  const timerRef = useRef(null);

  useEffect(() => {
    if (bottomRef.current) bottomRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [messages, isStreaming]);

  // Timer
  useEffect(() => {
    if (drillStarted && !timerRef.current) {
      timerRef.current = setInterval(() => setElapsed(p => p + 1), 1000);
    }
    return () => {};
  }, [drillStarted]);

  function clearTimer() {
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null; }
    setElapsed(0);
  }

  const speak = useCallback((text) => {
    if (!audioEnabled || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const clean = stripMarkdown(text);
    if (!clean) return;
    const utterance = new SpeechSynthesisUtterance(clean);
    const applyVoice = () => {
      const voices = window.speechSynthesis.getVoices();
      if (voices.length > 0) { const v = selectVoice(voices); if (v) utterance.voice = v; }
      utterance.rate = 0.92; utterance.pitch = 0.95; utterance.volume = 1.0;
      window.speechSynthesis.speak(utterance);
    };
    const voices = window.speechSynthesis.getVoices();
    if (voices.length > 0) applyVoice();
    else { window.speechSynthesis.onvoiceschanged = () => { window.speechSynthesis.onvoiceschanged = null; applyVoice(); }; }
  }, [audioEnabled]);

  const stopSpeaking = useCallback(() => { if (window.speechSynthesis) window.speechSynthesis.cancel(); }, []);

  function appendToLastCoach(chunk) {
    lastCoachTextRef.current += chunk;
    setMessages(prev => {
      const updated = [...prev];
      const last = updated[updated.length - 1];
      if (last && last.role === 'coach') updated[updated.length - 1] = { ...last, content: last.content + chunk };
      else updated.push({ role: 'coach', content: chunk });
      return updated;
    });
  }

  async function handleStart(e) {
    e.preventDefault();
    setError(''); setMessages([]); setDrillStarted(false); setIsStreaming(true);
    lastCoachTextRef.current = ''; stopSpeaking(); clearTimer();
    setMessages([{ role: 'coach', content: '' }]);
    try {
      await streamPost('/api/drill/start', { type: drillType, side, difficulty },
        chunk => appendToLastCoach(chunk),
        () => { setIsStreaming(false); setDrillStarted(true); speak(lastCoachTextRef.current); },
      );
    } catch (err) { setError('Failed to start drill: ' + err.message); setIsStreaming(false); }
  }

  async function handleRespond(e) {
    if (e?.preventDefault) e.preventDefault();
    if (!userInput.trim() || isStreaming) return;
    const userMsg = userInput.trim();
    setUserInput(''); setError('');
    lastCoachTextRef.current = ''; stopSpeaking();
    setMessages(prev => [...prev, { role: 'user', content: userMsg }, { role: 'coach', content: '' }]);
    setIsStreaming(true);
    try {
      await streamPost('/api/drill/respond', { message: userMsg },
        chunk => appendToLastCoach(chunk),
        () => { setIsStreaming(false); speak(lastCoachTextRef.current); },
      );
    } catch (err) { setError('Failed: ' + err.message); setIsStreaming(false); }
  }

  const handleTranscript = useCallback((transcript) => {
    const trimmed = transcript.trim();
    if (!trimmed) return;
    setUserInput(trimmed);
    pendingTranscriptRef.current = trimmed;
  }, []);

  useEffect(() => {
    if (pendingTranscriptRef.current && userInput === pendingTranscriptRef.current) {
      pendingTranscriptRef.current = '';
      setTimeout(() => { if (!isStreaming) handleRespond(null); }, 100);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userInput]);

  function startListening() {
    if (!SpeechRecognitionAPI || isListening || isStreaming) return;
    stopSpeaking();
    const recognition = new SpeechRecognitionAPI();
    recognition.continuous = false; recognition.interimResults = false; recognition.lang = 'en-US';
    recognition.onstart = () => setIsListening(true);
    recognition.onresult = e => handleTranscript(Array.from(e.results).map(r => r[0].transcript).join(' '));
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);
    recognitionRef.current = recognition;
    recognition.start();
  }

  function stopListening() {
    recognitionRef.current?.stop(); recognitionRef.current = null; setIsListening(false);
  }

  function handleReset() {
    stopListening(); stopSpeaking(); clearTimer();
    setDrillStarted(false); setMessages([]); setUserInput('');
    setError(''); setIsStreaming(false); lastCoachTextRef.current = '';
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="◆"
        title="Drill Coach"
        subtitle="Live CX and rebuttal practice with an AI coach. Mic support included."
        accentColor="var(--accent-red)"
      />

      {!drillStarted && messages.length === 0 && (
        <form onSubmit={handleStart} style={styles.form}>
          <div className="field">
            <label>Drill Type</label>
            <SegmentedControl options={DRILL_TYPES} value={drillType} onChange={setDrillType}
              accentColor="var(--accent-red)" disabled={isStreaming} />
          </div>
          <div className="field">
            <label>Your Side</label>
            <SegmentedControl options={SIDES} value={side} onChange={setSide}
              accentColor="var(--accent-red)" disabled={isStreaming} />
          </div>
          <div className="field">
            <label>Difficulty</label>
            <SegmentedControl options={DIFFICULTIES} value={difficulty} onChange={setDifficulty}
              accentColor="var(--accent-red)" disabled={isStreaming} />
          </div>
          {error && <div className="error-text">{error}</div>}
          <button type="submit" className="btn-primary" disabled={isStreaming} style={{
            alignSelf: 'flex-start', minWidth: 140,
            background: 'linear-gradient(135deg, var(--accent-red), #dc2626)',
          }}>
            {isStreaming ? 'Starting…' : 'Start Drill'}
          </button>
        </form>
      )}

      {messages.length > 0 && (
        <div style={styles.chatWrapper}>
          <div style={styles.chatHeader}>
            <div style={styles.chatHeaderLeft}>
              <span style={styles.chatBadge}>
                {drillType === 'cx' ? 'CX' : 'REBUTTAL'} — {side.toUpperCase()} — {difficulty.toUpperCase()}
              </span>
              {drillStarted && (
                <span style={styles.timer}>{formatTime(elapsed)}</span>
              )}
              {isListening && (
                <span style={styles.listeningBadge}>
                  <span style={styles.listeningDot} /> Listening…
                </span>
              )}
            </div>
            <div style={styles.chatHeaderRight}>
              <button onClick={() => { if (audioEnabled) stopSpeaking(); setAudioEnabled(p => !p); }}
                style={styles.iconBtn} title={audioEnabled ? 'Disable voice' : 'Enable voice'}>
                {audioEnabled ? '🔊' : '🔇'}
              </button>
              <button onClick={handleReset} className="btn-ghost" disabled={isStreaming}>
                New Drill
              </button>
            </div>
          </div>

          <div style={styles.chatLog}>
            {messages.map((msg, i) => (
              <Message key={i} role={msg.role} content={msg.content}
                isStreaming={isStreaming && i === messages.length - 1 && msg.role === 'coach'} />
            ))}
            <div ref={bottomRef} />
          </div>

          {drillStarted && (
            <form onSubmit={handleRespond} style={styles.inputRow}>
              <input type="text" value={userInput} onChange={e => setUserInput(e.target.value)}
                placeholder={isListening ? 'Listening…' : 'Type your response…'}
                disabled={isStreaming || isListening}
                style={{ ...styles.chatInput, ...(isListening ? styles.chatInputListening : {}) }}
                autoFocus
              />
              {SpeechRecognitionAPI && (
                <button type="button" onClick={() => isListening ? stopListening() : startListening()}
                  disabled={isStreaming}
                  style={{ ...styles.micBtn, ...(isListening ? styles.micBtnActive : {}) }}
                  title={isListening ? 'Stop listening' : 'Speak your response'}>
                  🎤
                </button>
              )}
              <button type="submit" className="btn-primary" disabled={isStreaming || !userInput.trim()}
                style={{ minWidth: 80, padding: '10px 18px', background: 'linear-gradient(135deg,var(--accent-red),#dc2626)' }}>
                Send
              </button>
            </form>
          )}
          {error && <div className="error-text" style={{ padding: '8px 16px' }}>{error}</div>}
        </div>
      )}
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920, display: 'flex', flexDirection: 'column' },
  form: { display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 520 },
  chatWrapper: { display: 'flex', flexDirection: 'column', background: 'var(--bg-surface)', border: '1px solid var(--border)', borderRadius: 'var(--radius-lg)', overflow: 'hidden' },
  chatHeader: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 16px', borderBottom: '1px solid var(--border)', background: 'var(--bg-elevated)' },
  chatHeaderLeft: { display: 'flex', alignItems: 'center', gap: 12 },
  chatHeaderRight: { display: 'flex', alignItems: 'center', gap: 8 },
  chatBadge: { fontSize: 11, fontWeight: 700, color: 'var(--accent-red)', letterSpacing: '0.08em' },
  timer: { fontSize: 11, fontWeight: 700, color: 'var(--text-muted)', fontVariantNumeric: 'tabular-nums', letterSpacing: '0.05em' },
  listeningBadge: { display: 'flex', alignItems: 'center', gap: 5, fontSize: 11, fontWeight: 700, color: 'var(--accent-red)' },
  listeningDot: { width: 7, height: 7, borderRadius: '50%', background: 'var(--accent-red)', animation: 'pulse 1s ease-in-out infinite', display: 'inline-block' },
  iconBtn: { background: 'transparent', border: '1px solid var(--border)', borderRadius: 'var(--radius-sm)', padding: '4px 8px', fontSize: 15, cursor: 'pointer', lineHeight: 1 },
  chatLog: { padding: 16, display: 'flex', flexDirection: 'column', gap: 10, maxHeight: '50vh', overflowY: 'auto' },
  message: { borderRadius: 'var(--radius-md)', padding: '12px 16px', maxWidth: '88%' },
  messageCoach: { background: 'rgba(248,113,113,0.06)', border: '1px solid rgba(248,113,113,0.15)', alignSelf: 'flex-start' },
  messageUser: { background: 'var(--bg-elevated)', border: '1px solid var(--border)', alignSelf: 'flex-end' },
  messageLabel: { fontSize: 10, fontWeight: 700, letterSpacing: '0.1em', marginBottom: 6 },
  messageBody: { fontSize: 14, color: 'var(--text-primary)', lineHeight: 1.65, whiteSpace: 'pre-wrap', wordBreak: 'break-word' },
  cursor: { display: 'inline-block', color: 'var(--accent-red)', animation: 'blink 1s step-end infinite', marginLeft: 1, fontWeight: 'bold' },
  inputRow: { display: 'flex', gap: 8, padding: '12px 16px', borderTop: '1px solid var(--border)', background: 'var(--bg-elevated)', alignItems: 'center' },
  chatInput: { flex: 1, borderRadius: 'var(--radius-md)' },
  chatInputListening: { borderColor: 'var(--accent-red)', boxShadow: '0 0 0 3px rgba(248,113,113,0.15)' },
  micBtn: { width: 38, height: 38, borderRadius: '50%', border: 'none', background: 'var(--bg-hover)', color: '#fff', fontSize: 16, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 },
  micBtnActive: { background: '#7f1d1d', animation: 'micRing 1s ease-out infinite' },
};
```

- [ ] **Step 2: Verify drill panel renders, timer counts up, difficulty selector shows**

```bash
cd frontend && npm run dev
# Navigate to /drill — start a CX drill, confirm timer ticks, mic ring animation fires
```

- [ ] **Step 3: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/DrillPanel.jsx
git commit -m "feat: DrillPanel — difficulty modes, speech timer, mic ring animation, red accent"
```

---

### Task 10: Run Full Tests + Final Lint

**Files:** No changes

- [ ] **Step 1: Run all existing tests**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
pytest --tb=short
```
Expected: 136 passed (design changes don't touch backend)

- [ ] **Step 2: Run frontend lint**

```bash
cd frontend && npm run lint
```
Expected: No errors

- [ ] **Step 3: Final commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add -A
git commit -m "feat: UI design overhaul complete — design system, all panels redesigned"
```
