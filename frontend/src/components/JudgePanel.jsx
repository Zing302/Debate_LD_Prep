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
    if (!paradigmText.trim()) {
      setError('Please paste the judge\'s paradigm text.');
      return;
    }
    setError('');
    setOutput('');
    setIsStreaming(true);

    try {
      await streamPost(
        '/api/judge',
        { paradigm_text: paradigmText.trim() },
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
        icon="◉"
        title="Judge Adaptation"
        subtitle="Paste your judge's paradigm from Tabroom. Get a classified breakdown, speed recommendations, and a tailored strategy to win their ballot."
        accentColor="var(--accent-gold)"
      />

      <form onSubmit={handleAnalyze} style={styles.form}>
        <div className="field">
          <label>Judge Paradigm Text</label>
          <textarea
            value={paradigmText}
            onChange={e => setParadigmText(e.target.value)}
            placeholder="Paste the judge's full paradigm here..."
            rows={10}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming}
          style={styles.btn}
        >
          {isStreaming ? 'Analyzing...' : 'Analyze Judge'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-gold)" />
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
  textarea: {
    width: '100%',
    resize: 'vertical',
    minHeight: 180,
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 160,
  },
};
