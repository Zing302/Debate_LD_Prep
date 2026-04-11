import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

export default function ShellGeneratorPanel() {
  const [shellType, setShellType] = useState('theory');
  const [violation, setViolation] = useState('');
  const [interp, setInterp] = useState('');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleGenerate(e) {
    e.preventDefault();
    if (!violation.trim()) return;
    setError('');
    setOutput('');
    setIsStreaming(true);
    try {
      await streamPost(
        '/api/shells',
        { type: shellType, violation: violation.trim(), interp: interp.trim() },
        (chunk) => setOutput(prev => prev + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) {
      setError('Stream failed: ' + err.message);
      setIsStreaming(false);
    }
  }

  const isTheory = shellType === 'theory';

  return (
    <div style={styles.page}>
      <PageHeader
        icon="🛡"
        title="Shell Generator"
        subtitle="Generate complete theory or kritik shells — interp, standards with analytics, voters, and 2AC responses."
        accentColor="var(--accent-amber)"
      />

      <form onSubmit={handleGenerate} style={styles.form}>
        <div className="field">
          <label>Shell Type</label>
          <SegmentedControl
            options={[
              { value: 'theory', label: 'Theory' },
              { value: 'kritik', label: 'Kritik' },
            ]}
            value={shellType}
            onChange={setShellType}
            accentColor="var(--accent-amber)"
            disabled={isStreaming}
          />
        </div>

        <div className="field">
          <label>{isTheory ? 'Violation / What to Indict' : 'Thesis / What to Critique'}</label>
          <textarea
            value={violation}
            onChange={e => setViolation(e.target.value)}
            placeholder={
              isTheory
                ? 'Describe the practice being indicted, e.g. "Opponent read multiple contradictory positions in the same round (spikes)"'
                : 'Describe the thesis, e.g. "Neoliberal economic framing in the resolution naturalizes exploitation"'
            }
            rows={4}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        <div className="field">
          <label>{isTheory ? 'Interpretation (optional)' : 'Alternative / Framing (optional)'}</label>
          <input
            type="text"
            value={interp}
            onChange={e => setInterp(e.target.value)}
            placeholder={
              isTheory
                ? 'Pre-written interpretation text to refine...'
                : 'Alternative text or framing to incorporate...'
            }
            disabled={isStreaming}
            style={styles.input}
          />
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming || !violation.trim()}
          style={styles.btn}
        >
          {isStreaming ? 'Generating Shell...' : `Generate ${isTheory ? 'Theory' : 'Kritik'} Shell`}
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
  textarea: {
    width: '100%',
    resize: 'vertical',
    minHeight: 100,
  },
  input: {
    width: '100%',
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 200,
  },
};
