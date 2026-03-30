import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';

const NAV_LINKS = [
  { to: '/scout',       label: 'Scout',        icon: '🔍' },
  { to: '/build-case',  label: 'Case Builder',  icon: '📋' },
  { to: '/strategy',    label: 'Strategy',      icon: '♟' },
  { to: '/judge',       label: 'Judge',         icon: '⚖' },
  { to: '/drill',       label: 'Drill Coach',   icon: '🎯' },
];

export default function Sidebar() {
  const [resolution, setResolution] = useState('');
  const [topicSaved, setTopicSaved] = useState(false);
  const [topicError, setTopicError] = useState('');

  async function handleSetTopic(e) {
    e.preventDefault();
    if (!resolution.trim()) return;
    setTopicError('');
    setTopicSaved(false);
    try {
      const res = await fetch('/api/topic', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ resolution: resolution.trim() }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setTopicSaved(true);
      setTimeout(() => setTopicSaved(false), 2500);
    } catch (err) {
      setTopicError('Failed to set topic');
    }
  }

  return (
    <aside style={styles.sidebar}>
      {/* Brand */}
      <div style={styles.brand}>
        <span style={styles.brandIcon}>⚔</span>
        <div>
          <div style={styles.brandTitle}>LD Prep AI</div>
          <div style={styles.brandSub}>Debate Dashboard</div>
        </div>
      </div>

      {/* Topic setter */}
      <form onSubmit={handleSetTopic} style={styles.topicForm}>
        <label style={styles.topicLabel}>Resolution</label>
        <textarea
          value={resolution}
          onChange={e => setResolution(e.target.value)}
          placeholder="Paste the resolution..."
          rows={3}
          style={styles.topicInput}
        />
        <button
          type="submit"
          style={topicSaved ? styles.topicBtnSaved : styles.topicBtn}
        >
          {topicSaved ? '✓ Saved' : 'Set Topic'}
        </button>
        {topicError && <div style={styles.topicError}>{topicError}</div>}
      </form>

      <div style={styles.divider} />

      {/* Navigation */}
      <nav style={styles.nav}>
        {NAV_LINKS.map(({ to, label, icon }) => (
          <NavLink
            key={to}
            to={to}
            style={({ isActive }) => ({
              ...styles.navLink,
              ...(isActive ? styles.navLinkActive : {}),
            })}
          >
            <span style={styles.navIcon}>{icon}</span>
            <span>{label}</span>
            {/* active bar rendered via left border on container */}
          </NavLink>
        ))}
      </nav>

      <div style={styles.footer}>
        <span style={styles.footerText}>National Circuit Ready</span>
      </div>
    </aside>
  );
}

const styles = {
  sidebar: {
    width: 240,
    minWidth: 240,
    background: '#13131a',
    borderRight: '1px solid #1e1e2e',
    display: 'flex',
    flexDirection: 'column',
    padding: '0',
    height: '100vh',
    position: 'sticky',
    top: 0,
    overflowY: 'auto',
  },
  brand: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '22px 18px 18px',
    borderBottom: '1px solid #1e1e2e',
  },
  brandIcon: {
    fontSize: 22,
  },
  brandTitle: {
    fontSize: 15,
    fontWeight: 700,
    color: '#e8e8f0',
    letterSpacing: '0.01em',
  },
  brandSub: {
    fontSize: 11,
    color: '#5a5a7a',
    marginTop: 1,
  },
  topicForm: {
    padding: '16px 14px 12px',
    display: 'flex',
    flexDirection: 'column',
    gap: 8,
  },
  topicLabel: {
    fontSize: 10,
    fontWeight: 700,
    color: '#5a5a7a',
    textTransform: 'uppercase',
    letterSpacing: '0.1em',
    marginBottom: 0,
  },
  topicInput: {
    background: '#0f0f13',
    border: '1px solid #2a2a3a',
    color: '#e8e8f0',
    borderRadius: 6,
    padding: '8px 10px',
    fontSize: 12,
    fontFamily: 'inherit',
    resize: 'vertical',
    outline: 'none',
    lineHeight: 1.5,
    transition: 'border-color 0.15s',
  },
  topicBtn: {
    background: '#6c63ff',
    color: '#fff',
    border: 'none',
    borderRadius: 6,
    padding: '7px 12px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'background 0.15s',
  },
  topicBtnSaved: {
    background: '#2a8a4a',
    color: '#fff',
    border: 'none',
    borderRadius: 6,
    padding: '7px 12px',
    fontSize: 12,
    fontWeight: 600,
    cursor: 'default',
  },
  topicError: {
    color: '#ff6b6b',
    fontSize: 11,
  },
  divider: {
    height: 1,
    background: '#1e1e2e',
    margin: '0 14px',
  },
  nav: {
    display: 'flex',
    flexDirection: 'column',
    padding: '10px 0',
    flex: 1,
  },
  navLink: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '10px 18px',
    color: '#7070a0',
    textDecoration: 'none',
    fontSize: 13,
    fontWeight: 500,
    borderLeft: '3px solid transparent',
    transition: 'all 0.15s ease',
  },
  navLinkActive: {
    color: '#c8c4ff',
    background: '#1a1a2e',
    borderLeft: '3px solid #6c63ff',
  },
  navIcon: {
    fontSize: 16,
    width: 22,
    textAlign: 'center',
  },
  footer: {
    padding: '14px 18px',
    borderTop: '1px solid #1e1e2e',
  },
  footerText: {
    fontSize: 10,
    color: '#3a3a5a',
    textTransform: 'uppercase',
    letterSpacing: '0.1em',
  },
};
