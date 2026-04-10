import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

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
      <PageHeader
        icon="◎"
        title="Strategy Advisor"
        subtitle="Get a concrete, data-driven game plan for your upcoming round based on your session context."
        accentColor="var(--accent-amber)"
      />

      <form onSubmit={handleStrategy} style={styles.form}>
        <div className="field">
          <label>Your Side</label>
          <SegmentedControl
            options={[{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }]}
            value={side}
            onChange={setSide}
            accentColor="var(--accent-amber)"
            disabled={isStreaming}
          />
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

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-amber)" />
    </div>
  );
}

const styles = {
  page: {
    padding: '36px 40px',
    maxWidth: 900,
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
    background: 'var(--bg-elevated)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    padding: '10px 14px',
    fontSize: 13,
    color: 'var(--text-secondary)',
    lineHeight: 1.5,
  },
  infoIcon: {
    color: 'var(--accent-amber)',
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
