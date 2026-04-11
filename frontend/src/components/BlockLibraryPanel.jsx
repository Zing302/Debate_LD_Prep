import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

export default function BlockLibraryPanel() {
  const [argument, setArgument] = useState('');
  const [side, setSide] = useState('Neg');
  const [responseType, setResponseType] = useState('deny');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleGenerate(e) {
    e.preventDefault();
    if (!argument.trim()) return;
    setError('');
    setOutput('');
    setIsStreaming(true);
    try {
      await streamPost(
        '/api/blocks',
        { argument: argument.trim(), side, response_type: responseType },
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
        icon="🗂"
        title="Block Library"
        subtitle="Paste any argument and get a full structured block — tag line, responses with warrants, extension, impact, voting issue."
        accentColor="var(--accent-violet)"
      />

      <form onSubmit={handleGenerate} style={styles.form}>
        <div className="field">
          <label>Argument to Block</label>
          <textarea
            value={argument}
            onChange={e => setArgument(e.target.value)}
            placeholder="Paste the argument text, tagline, or contention you want to block..."
            rows={5}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        <div style={styles.controlRow}>
          <div className="field">
            <label>Your Side</label>
            <SegmentedControl
              options={[{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }]}
              value={side}
              onChange={setSide}
              accentColor="var(--accent-violet)"
              disabled={isStreaming}
            />
          </div>
          <div className="field">
            <label>Response Type</label>
            <SegmentedControl
              options={[
                { value: 'deny', label: 'Deny' },
                { value: 'turn', label: 'Turn' },
                { value: 'concede_extend', label: 'Concede & Extend' },
              ]}
              value={responseType}
              onChange={setResponseType}
              accentColor="var(--accent-violet)"
              disabled={isStreaming}
            />
          </div>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming || !argument.trim()}
          style={styles.btn}
        >
          {isStreaming ? 'Generating Block...' : 'Generate Block'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-violet)" />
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
    minHeight: 110,
  },
  controlRow: {
    display: 'flex',
    gap: 32,
    flexWrap: 'wrap',
    alignItems: 'flex-end',
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 180,
  },
};
