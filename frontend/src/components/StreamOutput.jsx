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
