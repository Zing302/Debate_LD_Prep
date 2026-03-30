import React, { useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';

export default function StreamOutput({ content, isStreaming }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [content]);

  if (!content && !isStreaming) return null;

  return (
    <div style={styles.card}>
      <div style={styles.content}>
        <ReactMarkdown
          components={{
            h1: ({ children }) => <h1 style={styles.h1}>{children}</h1>,
            h2: ({ children }) => <h2 style={styles.h2}>{children}</h2>,
            h3: ({ children }) => <h3 style={styles.h3}>{children}</h3>,
            strong: ({ children }) => <strong style={styles.strong}>{children}</strong>,
            em: ({ children }) => <em style={{ color: '#a0a0c0' }}>{children}</em>,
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
    background: '#1a1a24',
    border: '1px solid #2a2a3a',
    borderRadius: '12px',
    padding: '24px 28px',
    marginTop: '20px',
    maxHeight: '72vh',
    overflowY: 'auto',
  },
  content: {
    color: '#e8e8f0',
    fontSize: '14px',
    lineHeight: '1.8',
  },
  h1: { color: '#ffffff', fontSize: '18px', fontWeight: 700, marginBottom: '12px', marginTop: '20px' },
  h2: { color: '#c8c8e0', fontSize: '16px', fontWeight: 700, marginBottom: '8px', marginTop: '18px', borderBottom: '1px solid #2a2a3a', paddingBottom: '4px' },
  h3: { color: '#b0b0d0', fontSize: '14px', fontWeight: 600, marginBottom: '6px', marginTop: '14px' },
  strong: { color: '#a78bfa', fontWeight: 700 },
  p: { marginBottom: '10px' },
  li: { marginBottom: '4px', marginLeft: '8px' },
  ul: { paddingLeft: '20px', marginBottom: '10px' },
  ol: { paddingLeft: '20px', marginBottom: '10px' },
  hr: { border: 'none', borderTop: '1px solid #2a2a3a', margin: '16px 0' },
  code: { background: '#0f0f1a', color: '#7c6fff', padding: '2px 6px', borderRadius: '4px', fontSize: '13px' },
  cursor: {
    display: 'inline-block',
    color: '#6c63ff',
    animation: 'blink 1s step-end infinite',
    marginLeft: '1px',
    fontWeight: 'bold',
  },
};

if (typeof document !== 'undefined' && !document.getElementById('blink-style')) {
  const style = document.createElement('style');
  style.id = 'blink-style';
  style.textContent = `@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }`;
  document.head.appendChild(style);
}
