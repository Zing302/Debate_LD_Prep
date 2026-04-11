import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';

export default function TopicAnalysisPanel() {
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleAnalyze() {
    setError('');
    setOutput('');
    setIsStreaming(true);
    try {
      await streamPost(
        '/api/topic-analysis',
        {},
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
        icon="📖"
        title="Topic Analysis"
        subtitle="Deep resolution breakdown — key terms, philosophical literature, best frameworks per side, contentions, and stock objections."
        accentColor="var(--accent-teal)"
      />

      <div style={styles.actions}>
        <button
          type="button"
          className="btn-primary"
          onClick={handleAnalyze}
          disabled={isStreaming}
          style={styles.btn}
        >
          {isStreaming ? 'Analyzing...' : 'Analyze Resolution'}
        </button>
        <span style={styles.hint}>
          Uses the resolution you've set in the sidebar
        </span>
      </div>

      {error && <div className="error-text" style={{ marginTop: 12 }}>{error}</div>}

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-teal)" />
    </div>
  );
}

const styles = {
  page: {
    padding: '36px 40px',
    maxWidth: 900,
  },
  actions: {
    display: 'flex',
    alignItems: 'center',
    gap: 16,
    flexWrap: 'wrap',
  },
  btn: {
    minWidth: 180,
  },
  hint: {
    fontSize: 13,
    color: 'var(--text-muted)',
  },
};
