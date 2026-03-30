import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';

export default function ScoutPanel() {
  const [name, setName] = useState('');
  const [school, setSchool] = useState('');

  // Main scouting report state
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [scoutDone, setScoutDone] = useState(false);
  const [error, setError] = useState('');

  // Opponent POV (weaknesses) state
  const [povOutput, setPovOutput] = useState('');
  const [isPovStreaming, setIsPovStreaming] = useState(false);
  const [povError, setPovError] = useState('');

  async function handleScout(e) {
    e.preventDefault();
    if (!name.trim()) {
      setError('Debater name is required.');
      return;
    }
    setError('');
    setOutput('');
    setPovOutput('');
    setPovError('');
    setScoutDone(false);
    setIsStreaming(true);

    try {
      await streamPost(
        '/api/scout',
        { name: name.trim(), school: school.trim() },
        (chunk) => setOutput(prev => prev + chunk),
        () => {
          setIsStreaming(false);
          setScoutDone(true);
        },
      );
    } catch (err) {
      setError('Stream failed: ' + err.message);
      setIsStreaming(false);
    }
  }

  async function handleScoutPov() {
    setPovError('');
    setPovOutput('');
    setIsPovStreaming(true);

    try {
      await streamPost(
        '/api/scout/pov',
        { name: name.trim(), school: school.trim() },
        (chunk) => setPovOutput(prev => prev + chunk),
        () => setIsPovStreaming(false),
      );
    } catch (err) {
      setPovError('Stream failed: ' + err.message);
      setIsPovStreaming(false);
    }
  }

  return (
    <div style={styles.page}>
      <h1 style={styles.heading}>Opponent Scout</h1>
      <p style={styles.sub}>
        Look up an opponent's disclosure record and generate a strategic scouting report.
      </p>

      <form onSubmit={handleScout} style={styles.form}>
        <div style={styles.row}>
          <div className="field" style={styles.fieldWide}>
            <label>Debater Name</label>
            <input
              type="text"
              value={name}
              onChange={e => setName(e.target.value)}
              placeholder="e.g. Alex Johnson"
              style={styles.input}
              disabled={isStreaming || isPovStreaming}
            />
          </div>
          <div className="field" style={styles.fieldWide}>
            <label>School (optional)</label>
            <input
              type="text"
              value={school}
              onChange={e => setSchool(e.target.value)}
              placeholder="e.g. Strake Jesuit"
              style={styles.input}
              disabled={isStreaming || isPovStreaming}
            />
          </div>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming || isPovStreaming}
          style={styles.btn}
        >
          {isStreaming ? 'Scouting...' : 'Scout Opponent'}
        </button>
      </form>

      {/* Primary scouting report */}
      {(output || isStreaming) && (
        <div style={styles.reportSection}>
          <StreamOutput content={output} isStreaming={isStreaming} />
        </div>
      )}

      {/* "Scout Their Weaknesses" button — only appears after initial scout finishes */}
      {scoutDone && !isPovStreaming && !povOutput && (
        <div style={styles.povButtonRow}>
          <button
            type="button"
            onClick={handleScoutPov}
            style={styles.povBtn}
          >
            Scout Their Weaknesses
          </button>
          <span style={styles.povBtnHint}>
            Analyzes what arguments and strategies beat this opponent
          </span>
        </div>
      )}

      {/* Re-run weaknesses button after it has already loaded */}
      {scoutDone && !isPovStreaming && povOutput && (
        <div style={styles.povButtonRow}>
          <button
            type="button"
            onClick={handleScoutPov}
            style={{ ...styles.povBtn, ...styles.povBtnSecondary }}
          >
            Re-analyze Weaknesses
          </button>
        </div>
      )}

      {/* Opponent POV / weaknesses section */}
      {(povOutput || isPovStreaming) && (
        <div style={styles.povSection}>
          <div style={styles.povHeader}>
            <span style={styles.povLabel}>What Beats Them</span>
            <span style={styles.povSubLabel}>
              Loss-pattern analysis — arguments and strategies that win against {name || 'this opponent'}
            </span>
          </div>
          {povError && <div className="error-text" style={{ margin: '8px 16px' }}>{povError}</div>}
          <StreamOutput content={povOutput} isStreaming={isPovStreaming} />
        </div>
      )}

      {!povOutput && !isPovStreaming && povError && (
        <div className="error-text" style={{ marginTop: 12 }}>{povError}</div>
      )}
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
  input: {
    width: '100%',
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 160,
  },
  reportSection: {
    marginTop: 8,
  },
  povButtonRow: {
    display: 'flex',
    alignItems: 'center',
    gap: 16,
    marginTop: 20,
    flexWrap: 'wrap',
  },
  povBtn: {
    background: '#6c63ff',
    color: '#fff',
    border: 'none',
    borderRadius: 8,
    padding: '10px 22px',
    fontSize: 14,
    fontWeight: 700,
    cursor: 'pointer',
    transition: 'background 0.15s',
    whiteSpace: 'nowrap',
  },
  povBtnSecondary: {
    background: '#4a4480',
  },
  povBtnHint: {
    color: '#6868a0',
    fontSize: 13,
  },
  povSection: {
    marginTop: 24,
    background: '#1e1a2e',
    border: '1px solid #3a2a5a',
    borderRadius: 12,
    overflow: 'hidden',
  },
  povHeader: {
    padding: '14px 20px',
    borderBottom: '1px solid #3a2a5a',
    background: '#221d38',
    display: 'flex',
    flexDirection: 'column',
    gap: 4,
  },
  povLabel: {
    fontSize: 13,
    fontWeight: 700,
    color: '#a78bfa',
    letterSpacing: '0.08em',
    textTransform: 'uppercase',
  },
  povSubLabel: {
    fontSize: 12,
    color: '#7060a0',
  },
};
