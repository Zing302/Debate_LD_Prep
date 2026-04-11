import React, { useState, useEffect } from 'react';
import { NavLink } from 'react-router-dom';

const NAV_LINKS = [
  { to: '/scout',          label: 'Scout',         icon: '⬡', accent: 'var(--accent-cyan)' },
  { to: '/build-case',     label: 'Case Builder',  icon: '◈', accent: 'var(--accent-violet)' },
  { to: '/strategy',       label: 'Strategy',      icon: '◎', accent: 'var(--accent-amber)' },
  { to: '/judge',          label: 'Judge',         icon: '◉', accent: 'var(--accent-gold)' },
  { to: '/drill',          label: 'Drill Coach',   icon: '◆', accent: 'var(--accent-red)' },
  { to: '/topic-analysis', label: 'Topic',         icon: '◫', accent: 'var(--accent-teal)' },
  { to: '/blocks',         label: 'Blocks',        icon: '▣', accent: 'var(--accent-violet)' },
  { to: '/shells',         label: 'Shells',        icon: '◭', accent: 'var(--accent-amber)' },
  { to: '/philosophy',     label: 'Philosophy',    icon: '◬', accent: 'var(--accent-violet)' },
  { to: '/debrief',        label: 'Debrief',       icon: '◐', accent: 'var(--accent-green)' },
];

export default function Sidebar() {
  const [resolution, setResolution] = useState('');
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState('');
  const [topicSaved, setTopicSaved] = useState(false);
  const [topicError, setTopicError] = useState('');
  const [session, setSession] = useState(null);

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
        <StatusDot on={topicSet}        label="Topic set" />
        <StatusDot on={opponentScouted} label="Opponent scouted" />
        <StatusDot on={judgeLoaded}     label="Judge loaded" />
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
