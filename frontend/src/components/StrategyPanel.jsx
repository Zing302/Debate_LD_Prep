import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';

const SIDES = ['Aff', 'Neg'];

export default function StrategyPanel() {
  const [side, setSide] = useState('Aff');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleStrategy(e) {
    e.preventDefault();
    setError('');
    setOutput('');
    setIsStreaming(true);

    try {
      await streamPost(
        '/api/strategy',
        { side },
        (chunk) => setOutput(prev => prev + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) {
      setError('Stream failed: ' + err.message);
      setIsStreaming(false);
    }
  }

  return (
    <div style={styles.page}>
      <h1 style={styles.heading}>Strategy Advisor</h1>
      <p style={styles.sub}>
        Get a concrete, data-driven game plan for your upcoming round based on your session context.
      </p>

      <form onSubmit={handleStrategy} style={styles.form}>
        <div className="field">
          <label>Your Side</label>
          <div className="seg-group">
            {SIDES.map(s => (
              <button
                key={s}
                type="button"
                onClick={() => setSide(s)}
                disabled={isStreaming}
                className={`seg-btn${side === s ? ' seg-btn--active' : ''}`}
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        <div style={styles.contextNote}>
          <span style={styles.infoIcon}>ℹ</span>
          Strategy uses your scouted opponent, set judge, and topic. Set those first for best results.
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming}
          style={styles.btn}
        >
          {isStreaming ? 'Generating Strategy...' : 'Get Strategy'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} />
    </div>
  );
}

const styles = {
  page: {
    padding: '36px 40px',
    maxWidth: 900,
  },
  heading: {
    fontSize: 28,
    fontWeight: 700,
    color: '#e8e8f0',
    marginBottom: 8,
  },
  sub: {
    color: '#6868a0',
    fontSize: 14,
    marginBottom: 28,
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: 16,
  },
  contextNote: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: 8,
    background: '#1a1a2e',
    border: '1px solid #2a2a4a',
    borderRadius: 8,
    padding: '10px 14px',
    fontSize: 13,
    color: '#8888cc',
    lineHeight: 1.5,
  },
  infoIcon: {
    color: '#6c63ff',
    fontStyle: 'normal',
    fontWeight: 700,
    flexShrink: 0,
    marginTop: 1,
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 180,
  },
};
