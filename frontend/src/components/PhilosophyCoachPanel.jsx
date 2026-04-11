import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';

const FRAMEWORKS = [
  { value: 'Kantian Deontology', label: 'Kant', desc: 'Categorical imperative, dignity, autonomy' },
  { value: 'Utilitarianism', label: 'Util', desc: 'Maximize welfare, Singer, Mill' },
  { value: 'Contractualism', label: 'Contractualism', desc: 'Rawls, Scanlon — agreement principles' },
  { value: 'Virtue Ethics', label: 'Virtue Ethics', desc: 'Aristotle, flourishing, character' },
  { value: 'Care Ethics', label: 'Care Ethics', desc: 'Noddings, Gilligan, relational ontology' },
  { value: 'Natural Law Theory', label: 'Natural Law', desc: 'Finnis, Grisez, intrinsic goods' },
  { value: 'Rawlsian Liberalism', label: 'Rawls', desc: 'Difference principle, veil of ignorance' },
  { value: 'Libertarianism', label: 'Libertarianism', desc: 'Nozick, self-ownership, entitlement' },
  { value: 'Constructivism', label: 'Constructivism', desc: 'Korsgaard, self-constitution' },
];

export default function PhilosophyCoachPanel() {
  const [framework, setFramework] = useState('Kantian Deontology');
  const [applyToTopic, setApplyToTopic] = useState(true);
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleExplain() {
    setError('');
    setOutput('');
    setIsStreaming(true);
    try {
      await streamPost(
        '/api/philosophy',
        { framework, apply_to_topic: applyToTopic },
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
        icon="🧠"
        title="Philosophy Coach"
        subtitle="Deep-dive on philosophical frameworks — theory, strongest LD applications, live objections, and common misuses."
        accentColor="var(--accent-violet)"
      />

      <div style={styles.section}>
        <div style={styles.sectionLabel}>Select Framework</div>
        <div style={styles.frameworkGrid}>
          {FRAMEWORKS.map(({ value, label, desc }) => {
            const active = framework === value;
            return (
              <button
                key={value}
                type="button"
                disabled={isStreaming}
                onClick={() => setFramework(value)}
                style={{
                  ...styles.frameworkCard,
                  border: active ? '1px solid var(--accent-violet)' : '1px solid var(--border)',
                  background: active ? 'var(--bg-elevated)' : 'var(--bg-surface)',
                }}
              >
                <span style={styles.frameworkLabel}>{label}</span>
                <span style={styles.frameworkDesc}>{desc}</span>
              </button>
            );
          })}
        </div>
      </div>

      <div style={styles.optionRow}>
        <label style={styles.checkLabel}>
          <input
            type="checkbox"
            checked={applyToTopic}
            onChange={e => setApplyToTopic(e.target.checked)}
            disabled={isStreaming}
            style={styles.checkbox}
          />
          Apply to current resolution
        </label>
        <span style={styles.checkHint}>
          Shows how this framework specifically plays out on your set topic
        </span>
      </div>

      {error && <div className="error-text" style={{ marginTop: 8 }}>{error}</div>}

      <button
        type="button"
        className="btn-primary"
        onClick={handleExplain}
        disabled={isStreaming}
        style={styles.btn}
      >
        {isStreaming ? 'Explaining...' : `Explain ${framework.split(' ')[0]}`}
      </button>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-violet)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 900 },
  section: { marginBottom: 20 },
  sectionLabel: { fontSize: 11, fontWeight: 700, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.09em', marginBottom: 10 },
  frameworkGrid: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 10 },
  frameworkCard: { display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 4, padding: '12px 14px', borderRadius: 'var(--radius-md)', cursor: 'pointer', transition: 'all 0.15s', outline: 'none', textAlign: 'left' },
  frameworkLabel: { fontSize: 13, fontWeight: 700, color: 'var(--text-primary)' },
  frameworkDesc: { fontSize: 11, color: 'var(--text-muted)', lineHeight: 1.4 },
  optionRow: { display: 'flex', alignItems: 'center', gap: 12, marginBottom: 20, flexWrap: 'wrap' },
  checkLabel: { display: 'flex', alignItems: 'center', gap: 8, fontSize: 13, color: 'var(--text-secondary)', cursor: 'pointer' },
  checkbox: { accentColor: 'var(--accent-violet)', width: 15, height: 15 },
  checkHint: { fontSize: 12, color: 'var(--text-muted)' },
  btn: { minWidth: 180, marginBottom: 0 },
};
