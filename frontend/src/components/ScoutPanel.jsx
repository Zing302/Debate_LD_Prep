import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const TAB_REPORT = 'report';
const TAB_WEAKNESSES = 'weaknesses';
const TAB_NEG_BLOCKS = 'neg_blocks';

const TAB_OPTIONS = [
  { value: TAB_REPORT, label: 'Scouting Report' },
  { value: TAB_WEAKNESSES, label: 'Weaknesses' },
  { value: TAB_NEG_BLOCKS, label: 'Neg Blocks' },
];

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

  // Neg blocks state
  const [blocksOutput, setBlocksOutput] = useState('');
  const [isBlocksStreaming, setIsBlocksStreaming] = useState(false);
  const [blocksError, setBlocksError] = useState('');

  // Tab state
  const [activeTab, setActiveTab] = useState(TAB_REPORT);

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
    setActiveTab(TAB_REPORT);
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

  async function handleNegBlocks() {
    setBlocksError('');
    setBlocksOutput('');
    setIsBlocksStreaming(true);
    try {
      await streamPost(
        '/api/scout/blocks',
        { name: name.trim(), school: school.trim() },
        (chunk) => setBlocksOutput(prev => prev + chunk),
        () => setIsBlocksStreaming(false),
      );
    } catch (err) {
      setBlocksError('Stream failed: ' + err.message);
      setIsBlocksStreaming(false);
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

  function handleTabChange(tab) {
    setActiveTab(tab);
    if (tab === TAB_WEAKNESSES && !povOutput && !isPovStreaming) {
      handleScoutPov();
    }
    if (tab === TAB_NEG_BLOCKS && !blocksOutput && !isBlocksStreaming) {
      handleNegBlocks();
    }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="⬡"
        title="Opponent Scout"
        subtitle="Look up an opponent's disclosure record and generate a strategic scouting report."
        accentColor="var(--accent-cyan)"
      />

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
              disabled={isStreaming || isPovStreaming || isBlocksStreaming}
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
              disabled={isStreaming || isPovStreaming || isBlocksStreaming}
            />
          </div>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button
          type="submit"
          className="btn-primary"
          disabled={isStreaming || isPovStreaming || isBlocksStreaming}
          style={styles.btn}
        >
          {isStreaming ? 'Scouting...' : 'Scout Opponent'}
        </button>
      </form>

      {/* Tab bar — only appears after initial scout finishes */}
      {scoutDone && (
        <div style={styles.tabRow}>
          <SegmentedControl
            options={TAB_OPTIONS}
            value={activeTab}
            onChange={handleTabChange}
            accentColor="var(--accent-cyan)"
            disabled={isStreaming || isPovStreaming || isBlocksStreaming}
          />
        </div>
      )}

      {/* Tab content */}
      {(output || isStreaming) && (!scoutDone || activeTab === TAB_REPORT) && (
        <div style={styles.outputSection}>
          <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-cyan)" />
        </div>
      )}

      {scoutDone && activeTab === TAB_WEAKNESSES && (
        <div style={styles.outputSection}>
          {povError && <div className="error-text" style={{ marginBottom: 12 }}>{povError}</div>}
          <StreamOutput content={povOutput} isStreaming={isPovStreaming} accentColor="var(--accent-cyan)" />
        </div>
      )}

      {scoutDone && activeTab === TAB_NEG_BLOCKS && (
        <div style={styles.outputSection}>
          {blocksError && <div className="error-text" style={{ marginBottom: 12 }}>{blocksError}</div>}
          <StreamOutput content={blocksOutput} isStreaming={isBlocksStreaming} accentColor="var(--accent-cyan)" />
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
  tabRow: {
    marginTop: 28,
    marginBottom: 20,
  },
  outputSection: {
    marginTop: 8,
  },
  disabledTab: {
    marginTop: 24,
    padding: '32px 24px',
    background: 'var(--bg-elevated)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-lg)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  disabledTabText: {
    color: 'var(--text-muted)',
    fontSize: 14,
    fontStyle: 'italic',
  },
};
