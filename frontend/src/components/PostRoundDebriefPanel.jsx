import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

export default function PostRoundDebriefPanel() {
  const [notes, setNotes] = useState('');
  const [side, setSide] = useState('Aff');
  const [result, setResult] = useState('loss');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleDebrief(e) {
    e.preventDefault();
    if (!notes.trim()) return;
    setError('');
    setOutput('');
    setIsStreaming(true);
    try {
      await streamPost(
        '/api/debrief',
        { notes: notes.trim(), side, result },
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
        icon="📝"
        title="Post-Round Debrief"
        subtitle="Paste your flow or round notes and get a structured debrief — drops, concessions, argument quality, research gaps, and a coach summary."
        accentColor="var(--accent-green)"
      />

      <form onSubmit={handleDebrief} style={styles.form}>
        <div style={styles.controlRow}>
          <div className="field">
            <label>Your Side</label>
            <SegmentedControl
              options={[{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }]}
              value={side}
              onChange={setSide}
              accentColor="var(--accent-green)"
              disabled={isStreaming}
            />
          </div>
          <div className="field">
            <label>Result</label>
            <SegmentedControl
              options={[{ value: 'win', label: 'Win' }, { value: 'loss', label: 'Loss' }]}
              value={result}
              onChange={setResult}
              accentColor="var(--accent-green)"
              disabled={isStreaming}
            />
          </div>
        </div>

        <div className="field">
          <label>Round Notes</label>
          <textarea
            value={notes}
            onChange={e => setNotes(e.target.value)}
            placeholder="Paste your flow, speech notes, or describe what happened — what arguments were made, what you dropped, what the opponent ran, how the 2NR/2AR went..."
            rows={10}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming || !notes.trim()}
          style={styles.btn}
        >
          {isStreaming ? 'Debriefing...' : 'Get Debrief'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-green)" />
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
  controlRow: {
    display: 'flex',
    gap: 32,
    flexWrap: 'wrap',
    alignItems: 'flex-end',
  },
  textarea: {
    width: '100%',
    resize: 'vertical',
    minHeight: 200,
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 160,
  },
};
