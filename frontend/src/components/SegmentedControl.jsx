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
      {options.map((opt, idx) => {
        const active = opt.value === value;
        const isLast = idx === options.length - 1;
        return (
          <button
            key={opt.value}
            type="button"
            disabled={disabled}
            onClick={() => onChange(opt.value)}
            style={{
              ...styles.btn,
              borderRight: isLast ? 'none' : '1px solid var(--border)',
              ...(active ? {
                background: accentColor,
                color: '#fff',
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
    padding: '9px 22px',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'all 0.15s',
    outline: 'none',
  },
};
