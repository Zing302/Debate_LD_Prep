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
