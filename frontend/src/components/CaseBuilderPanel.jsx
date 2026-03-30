import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';

const SIDES = ['Aff', 'Neg'];

const STYLES = [
  { value: 'philosophy', label: 'Philosophy' },
  { value: 'larp',       label: 'LARP (Policy-Style)' },
  { value: 'tricks',     label: 'Tricks' },
  { value: 'kritik',     label: 'Kritik' },
  { value: 'theory',     label: 'Theory' },
  { value: 'traditional',label: 'Traditional' },
];

const JUDGE_TYPES = [
  { value: '',            label: 'No specific judge type' },
  { value: 'lay',         label: 'Lay' },
  { value: 'flow',        label: 'Flow' },
  { value: 'progressive', label: 'Progressive' },
  { value: 'traditional', label: 'Traditional' },
  { value: 'flay',        label: 'Flay (Hybrid)' },
];

export default function CaseBuilderPanel() {
  const [side, setSide] = useState('Aff');
  const [style, setStyle] = useState('philosophy');
  const [judgeType, setJudgeType] = useState('');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleBuild(e) {
    e.preventDefault();
    setError('');
    setOutput('');
    setIsStreaming(true);

    try {
      await streamPost(
        '/api/build-case',
        {
          side,
          style,
          judge_type: judgeType || null,
        },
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
      <h1 style={styles.heading}>Case Builder</h1>
      <p style={styles.sub}>
        Generate a complete, competition-ready LD case tailored to your side, style, and judge.
      </p>

      <form onSubmit={handleBuild} style={styles.form}>
        {/* Side toggle */}
        <div className="field">
          <label>Side</label>
          <div style={styles.toggleRow}>
            {SIDES.map(s => (
              <button
                key={s}
                type="button"
                onClick={() => setSide(s)}
                disabled={isStreaming}
                style={{
                  ...styles.toggleBtn,
                  ...(side === s ? styles.toggleBtnActive : {}),
                }}
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        <div style={styles.row}>
          {/* Style */}
          <div className="field" style={styles.fieldWide}>
            <label>Debate Style</label>
            <select
              value={style}
              onChange={e => setStyle(e.target.value)}
              disabled={isStreaming}
              style={styles.select}
            >
              {STYLES.map(({ value, label }) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>

          {/* Judge Type */}
          <div className="field" style={styles.fieldWide}>
            <label>Judge Type (optional)</label>
            <select
              value={judgeType}
              onChange={e => setJudgeType(e.target.value)}
              disabled={isStreaming}
              style={styles.select}
            >
              {JUDGE_TYPES.map(({ value, label }) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </div>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming}
          style={styles.btn}
        >
          {isStreaming ? 'Building Case...' : 'Build Case'}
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
  row: {
    display: 'flex',
    gap: 16,
    flexWrap: 'wrap',
  },
  fieldWide: {
    flex: 1,
    minWidth: 200,
  },
  toggleRow: {
    display: 'flex',
    gap: 8,
    marginTop: 2,
  },
  toggleBtn: {
    background: '#1a1a24',
    color: '#7070a0',
    border: '1px solid #2a2a3a',
    borderRadius: 8,
    padding: '9px 28px',
    fontSize: 14,
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'all 0.15s',
  },
  toggleBtnActive: {
    background: '#6c63ff',
    color: '#fff',
    border: '1px solid #6c63ff',
  },
  select: {
    width: '100%',
    cursor: 'pointer',
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 160,
  },
};
