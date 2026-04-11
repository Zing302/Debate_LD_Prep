import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const STYLES = [
  { value: 'philosophy',  label: 'Philosophy',  icon: '🏛' },
  { value: 'larp',        label: 'LARP',         icon: '📜' },
  { value: 'tricks',      label: 'Tricks',       icon: '🎭' },
  { value: 'kritik',      label: 'Kritik',       icon: '⚙' },
  { value: 'theory',      label: 'Theory',       icon: '⚖' },
  { value: 'traditional', label: 'Traditional',  icon: '🎓' },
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
  const [caseDone, setCaseDone] = useState(false);
  const [error, setError] = useState('');
  const [blockFileOutput, setBlockFileOutput] = useState('');
  const [isBlockFileStreaming, setIsBlockFileStreaming] = useState(false);

  async function handleBlockFile() {
    setBlockFileOutput('');
    setIsBlockFileStreaming(true);
    try {
      await streamPost(
        '/api/case/blocks',
        {},
        (chunk) => setBlockFileOutput(prev => prev + chunk),
        () => setIsBlockFileStreaming(false),
      );
    } catch {
      setIsBlockFileStreaming(false);
    }
  }

  async function handleBuild(e) {
    e.preventDefault();
    setError('');
    setOutput('');
    setCaseDone(false);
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
        () => {
          setIsStreaming(false);
          setCaseDone(true);
        },
      );
    } catch (err) {
      setError('Stream failed: ' + err.message);
      setIsStreaming(false);
    }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="◈"
        title="Case Builder"
        subtitle="Generate a complete, competition-ready LD case tailored to your side, style, and judge."
        accentColor="var(--accent-violet)"
      />

      <form onSubmit={handleBuild} style={styles.form}>
        {/* Side toggle */}
        <div className="field">
          <label>Side</label>
          <SegmentedControl
            options={[{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }]}
            value={side}
            onChange={setSide}
            accentColor="var(--accent-violet)"
            disabled={isStreaming}
          />
        </div>

        {/* Debate Style cards */}
        <div className="field">
          <label>Debate Style</label>
          <div style={styles.styleGrid}>
            {STYLES.map(({ value, label, icon }) => {
              const active = style === value;
              return (
                <button
                  key={value}
                  type="button"
                  disabled={isStreaming}
                  onClick={() => setStyle(value)}
                  style={{
                    ...styles.styleCard,
                    border: active
                      ? '1px solid var(--accent-violet)'
                      : '1px solid var(--border)',
                    background: active
                      ? 'var(--bg-elevated)'
                      : 'var(--bg-surface)',
                  }}
                >
                  <span style={styles.styleIcon}>{icon}</span>
                  <span style={styles.styleLabel}>{label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Judge Type */}
        <div className="field" style={styles.fieldNarrow}>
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

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-violet)" />

      {caseDone && (
        <div style={{ marginTop: 20 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <button
              type="button"
              className="btn-secondary"
              onClick={handleBlockFile}
              disabled={isStreaming || isBlockFileStreaming}
            >
              {isBlockFileStreaming ? 'Generating...' : 'Generate Block File'}
            </button>
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Pre-emptive blocks against the most common responses to this case
            </span>
          </div>
          {blockFileOutput || isBlockFileStreaming ? (
            <StreamOutput content={blockFileOutput} isStreaming={isBlockFileStreaming} accentColor="var(--accent-violet)" />
          ) : null}
        </div>
      )}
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
  styleGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(3, 1fr)',
    gap: 10,
    marginTop: 6,
  },
  styleCard: {
    display: 'flex',
    alignItems: 'center',
    gap: 10,
    padding: '12px 16px',
    borderRadius: 'var(--radius-md)',
    cursor: 'pointer',
    transition: 'all 0.15s',
    textAlign: 'left',
    outline: 'none',
  },
  styleIcon: {
    fontSize: 18,
    lineHeight: 1,
  },
  styleLabel: {
    fontSize: 14,
    fontWeight: 600,
    color: 'var(--text-primary)',
  },
  fieldNarrow: {
    maxWidth: 320,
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
