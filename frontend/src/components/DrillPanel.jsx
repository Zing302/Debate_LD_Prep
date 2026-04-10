import React, { useState, useRef, useEffect, useCallback } from 'react';
import { streamPost } from '../hooks/useStream';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const DRILL_TYPES = [
  { value: 'cx',       label: 'CX Drill',       desc: 'Cross-examination practice' },
  { value: 'rebuttal', label: 'Rebuttal Drill',  desc: 'Rebuttal speech practice' },
];

// Strip markdown formatting before speaking
function stripMarkdown(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/\*(.+?)\*/g, '$1')
    .replace(/#{1,6}\s+/g, '')
    .replace(/`{1,3}[^`]*`{1,3}/g, '')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/^\s*[-*+]\s+/gm, '')
    .replace(/^\s*\d+\.\s+/gm, '')
    .replace(/_{1,2}(.+?)_{1,2}/g, '$1')
    .replace(/~~(.+?)~~/g, '$1')
    .trim();
}

// Pick the best available TTS voice — prefer high-quality natural voices
function selectVoice(voices) {
  // Ordered preference list — first match wins
  const preferred = [
    'Samantha',           // macOS premium voice
    'Karen',              // macOS Australian English
    'Daniel',             // macOS British English — authoritative
    'Google US English',  // Chrome on Linux/Windows
    'Microsoft David',    // Windows natural voice
    'Microsoft Mark',
    'Alex',               // older macOS
  ];
  for (const name of preferred) {
    const match = voices.find(v => v.name === name);
    if (match) return match;
  }
  // Fall back to first en-US voice, then any English voice
  return (
    voices.find(v => v.lang === 'en-US') ||
    voices.find(v => v.lang.startsWith('en')) ||
    voices[0] ||
    null
  );
}

// Detect SpeechRecognition support
const SpeechRecognitionAPI =
  typeof window !== 'undefined'
    ? window.SpeechRecognition || window.webkitSpeechRecognition
    : null;

// A single message bubble in the chat
function Message({ role, content, isStreaming }) {
  const isCoach = role === 'coach';
  return (
    <div style={{ ...styles.message, ...(isCoach ? styles.messageCoach : styles.messageUser) }}>
      <div style={styles.messageLabel}>{isCoach ? 'DRILL COACH' : 'YOU'}</div>
      <div style={styles.messageBody}>
        {content}
        {isStreaming && <span style={styles.cursor}>▋</span>}
      </div>
    </div>
  );
}

function formatTime(secs) {
  const m = Math.floor(secs / 60);
  const s = secs % 60;
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export default function DrillPanel() {
  const [drillType, setDrillType] = useState('cx');
  const [side, setSide] = useState('Aff');
  const [difficulty, setDifficulty] = useState('standard');
  const [drillStarted, setDrillStarted] = useState(false);
  const [messages, setMessages] = useState([]);
  const [userInput, setUserInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  // Voice state
  const [audioEnabled, setAudioEnabled] = useState(true);
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef(null);
  const pendingTranscriptRef = useRef('');

  // Timer state
  const [drillStartedAt, setDrillStartedAt] = useState(null);
  const [elapsedSecs, setElapsedSecs] = useState(0);

  const bottomRef = useRef(null);

  // Collect the full text of the last coach message for TTS
  const lastCoachTextRef = useRef('');

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [messages, isStreaming]);

  // Timer effect — increments every second while drill is active
  useEffect(() => {
    if (!drillStartedAt) return;
    const id = setInterval(() => {
      setElapsedSecs(Math.floor((Date.now() - drillStartedAt) / 1000));
    }, 1000);
    return () => clearInterval(id);
  }, [drillStartedAt]);

  // Speak text using Web Speech API TTS with best available voice
  const speak = useCallback((text) => {
    if (!audioEnabled || typeof window === 'undefined' || !window.speechSynthesis) return;
    window.speechSynthesis.cancel();
    const clean = stripMarkdown(text);
    if (!clean) return;

    const utterance = new SpeechSynthesisUtterance(clean);

    // Pick the best voice — voices may not be loaded yet, so handle both cases
    const applyVoice = () => {
      const voices = window.speechSynthesis.getVoices();
      if (voices.length > 0) {
        const voice = selectVoice(voices);
        if (voice) utterance.voice = voice;
      }
      // Authoritative, measured coaching cadence — slightly slower than default
      // so debate terminology lands clearly
      utterance.rate = 0.92;
      utterance.pitch = 0.95;  // slightly lower = more authoritative
      utterance.volume = 1.0;
      window.speechSynthesis.speak(utterance);
    };

    const voices = window.speechSynthesis.getVoices();
    if (voices.length > 0) {
      applyVoice();
    } else {
      // Voices load asynchronously on some browsers
      window.speechSynthesis.onvoiceschanged = () => {
        window.speechSynthesis.onvoiceschanged = null;
        applyVoice();
      };
    }
  }, [audioEnabled]);

  // Stop TTS when a new response starts
  const stopSpeaking = useCallback(() => {
    if (typeof window !== 'undefined' && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
  }, []);

  function appendToLastCoach(chunk) {
    lastCoachTextRef.current += chunk;
    setMessages(prev => {
      const updated = [...prev];
      const last = updated[updated.length - 1];
      if (last && last.role === 'coach') {
        updated[updated.length - 1] = { ...last, content: last.content + chunk };
      } else {
        updated.push({ role: 'coach', content: chunk });
      }
      return updated;
    });
  }

  async function handleStart(e) {
    e.preventDefault();
    setError('');
    setMessages([]);
    setDrillStarted(false);
    setIsStreaming(true);
    lastCoachTextRef.current = '';
    stopSpeaking();

    // Push an empty coach message that will fill in
    setMessages([{ role: 'coach', content: '' }]);

    try {
      await streamPost(
        '/api/drill/start',
        { type: drillType, side, difficulty },
        (chunk) => appendToLastCoach(chunk),
        () => {
          setIsStreaming(false);
          setDrillStarted(true);
          setDrillStartedAt(Date.now());
          speak(lastCoachTextRef.current);
        },
      );
    } catch (err) {
      setError('Failed to start drill: ' + err.message);
      setIsStreaming(false);
    }
  }

  async function handleRespond(e) {
    if (e && e.preventDefault) e.preventDefault();
    if (!userInput.trim() || isStreaming) return;

    const userMsg = userInput.trim();
    setUserInput('');
    setError('');
    lastCoachTextRef.current = '';
    stopSpeaking();

    // Append user message
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);

    // Prepare empty coach message
    setMessages(prev => [...prev, { role: 'coach', content: '' }]);
    setIsStreaming(true);

    try {
      await streamPost(
        '/api/drill/respond',
        { message: userMsg },
        (chunk) => appendToLastCoach(chunk),
        () => {
          setIsStreaming(false);
          speak(lastCoachTextRef.current);
        },
      );
    } catch (err) {
      setError('Failed to send response: ' + err.message);
      setIsStreaming(false);
    }
  }

  // Called when we have a final transcript from speech recognition
  const handleTranscript = useCallback((transcript) => {
    const trimmed = transcript.trim();
    if (!trimmed) return;
    setUserInput(trimmed);
    // We use a ref to trigger submit after state update
    pendingTranscriptRef.current = trimmed;
  }, []);

  // Auto-submit when pendingTranscriptRef is set and userInput is updated
  useEffect(() => {
    if (pendingTranscriptRef.current && userInput === pendingTranscriptRef.current) {
      pendingTranscriptRef.current = '';
      // Slight delay to let React flush the state before submitting
      setTimeout(() => {
        if (!isStreaming) {
          handleRespond(null);
        }
      }, 100);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [userInput]);

  function startListening() {
    if (!SpeechRecognitionAPI || isListening || isStreaming) return;
    stopSpeaking();

    const recognition = new SpeechRecognitionAPI();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onstart = () => setIsListening(true);

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map(r => r[0].transcript)
        .join(' ');
      handleTranscript(transcript);
    };

    recognition.onerror = () => {
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
  }

  function stopListening() {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      recognitionRef.current = null;
    }
    setIsListening(false);
  }

  function handleMicClick() {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  }

  function handleReset() {
    stopListening();
    stopSpeaking();
    setDrillStarted(false);
    setMessages([]);
    setUserInput('');
    setError('');
    setIsStreaming(false);
    lastCoachTextRef.current = '';
    setDrillStartedAt(null);
    setElapsedSecs(0);
  }

  // Derive WPM from user messages
  const userWordCount = messages
    .filter(m => m.role === 'user')
    .reduce((acc, m) => acc + m.content.trim().split(/\s+/).filter(Boolean).length, 0);
  const wpm = elapsedSecs > 10
    ? Math.round(userWordCount / (elapsedSecs / 60))
    : 0;

  return (
    <div style={styles.page}>
      <div style={styles.pageHeaderRow}>
        <PageHeader
          icon="◆"
          title="Drill Coach"
          subtitle="Live practice drills with an AI coach. Sharpen your CX and rebuttal skills in real time."
          accentColor="var(--accent-red)"
        />
        <button
          type="button"
          onClick={() => { if (audioEnabled) stopSpeaking(); setAudioEnabled(prev => !prev); }}
          title={audioEnabled ? 'Disable coach voice' : 'Enable coach voice'}
          style={styles.speakerBtn}
        >
          {audioEnabled ? '🔊' : '🔇'}
        </button>
      </div>

      {/* Config section — shown when not started */}
      {!drillStarted && messages.length === 0 && (
        <form onSubmit={handleStart} style={styles.form}>
          {/* Drill type */}
          <div className="field">
            <label>Drill Type</label>
            <SegmentedControl
              options={DRILL_TYPES.map(({ value, label }) => ({ value, label }))}
              value={drillType}
              onChange={setDrillType}
              accentColor="var(--accent-red)"
              disabled={isStreaming}
            />
          </div>

          {/* Side */}
          <div className="field">
            <label>Your Side</label>
            <SegmentedControl
              options={[{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }]}
              value={side}
              onChange={setSide}
              accentColor="var(--accent-red)"
              disabled={isStreaming}
            />
          </div>

          {/* Difficulty */}
          <div className="field">
            <label>Difficulty</label>
            <SegmentedControl
              options={[
                { value: 'easy', label: 'Easy' },
                { value: 'standard', label: 'Standard' },
                { value: 'aggressive', label: 'Aggressive' },
              ]}
              value={difficulty}
              onChange={setDifficulty}
              accentColor="var(--accent-red)"
              disabled={isStreaming}
            />
          </div>

          {error && <div className="error-text">{error}</div>}

          <button
            type="submit"
            className="btn-primary"
            disabled={isStreaming}
            style={styles.btn}
          >
            {isStreaming ? 'Starting...' : 'Start Drill'}
          </button>
        </form>
      )}

      {/* Chat interface */}
      {(messages.length > 0) && (
        <div style={styles.chatWrapper}>
          <div style={styles.chatHeader}>
            <div style={styles.chatHeaderLeft}>
              <span style={styles.chatBadge}>
                {drillType === 'cx' ? 'CX DRILL' : 'REBUTTAL DRILL'} — {side.toUpperCase()}
              </span>
              {drillStarted && (
                <span style={styles.timerBadge}>
                  {formatTime(elapsedSecs)}
                  {wpm > 0 && ` · ${wpm} WPM`}
                </span>
              )}
              {isListening && (
                <span style={styles.listeningBadge}>
                  <span style={styles.listeningDot} />
                  Listening...
                </span>
              )}
            </div>
            <div style={styles.chatHeaderRight}>
              <button
                onClick={() => {
                  if (audioEnabled) stopSpeaking();
                  setAudioEnabled(prev => !prev);
                }}
                title={audioEnabled ? 'Disable coach voice' : 'Enable coach voice'}
                style={styles.speakerBtnSmall}
              >
                {audioEnabled ? '🔊' : '🔇'}
              </button>
              <button
                onClick={handleReset}
                style={styles.resetBtn}
                disabled={isStreaming}
              >
                New Drill
              </button>
            </div>
          </div>

          <div style={styles.chatLog}>
            {messages.map((msg, i) => (
              <Message
                key={i}
                role={msg.role}
                content={msg.content}
                isStreaming={isStreaming && i === messages.length - 1 && msg.role === 'coach'}
              />
            ))}
            <div ref={bottomRef} />
          </div>

          {drillStarted && (
            <form onSubmit={handleRespond} style={styles.inputRow}>
              <input
                type="text"
                value={userInput}
                onChange={e => setUserInput(e.target.value)}
                placeholder={isListening ? 'Listening...' : 'Type your response...'}
                disabled={isStreaming || isListening}
                style={{
                  ...styles.chatInput,
                  ...(isListening ? styles.chatInputListening : {}),
                }}
                autoFocus
              />
              {/* Mic button — only shown if browser supports it */}
              {SpeechRecognitionAPI && (
                <button
                  type="button"
                  onClick={handleMicClick}
                  disabled={isStreaming}
                  title={isListening ? 'Stop listening' : 'Speak your response'}
                  style={{
                    ...styles.micBtn,
                    ...(isListening ? styles.micBtnActive : {}),
                  }}
                >
                  🎤
                </button>
              )}
              <button
                type="submit"
                className="btn-primary"
                disabled={isStreaming || !userInput.trim()}
                style={styles.sendBtn}
              >
                Send
              </button>
            </form>
          )}

          {error && <div className="error-text" style={{ padding: '8px 0' }}>{error}</div>}
        </div>
      )}
    </div>
  );
}

const styles = {
  page: {
    padding: '36px 40px',
    maxWidth: 900,
    display: 'flex',
    flexDirection: 'column',
  },
  pageHeaderRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  speakerBtn: {
    background: 'transparent',
    border: '1px solid var(--border)',
    borderRadius: 8,
    padding: '8px 12px',
    fontSize: 20,
    cursor: 'pointer',
    color: 'var(--text-primary)',
    lineHeight: 1,
    transition: 'border-color 0.15s',
    marginTop: 4,
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: 16,
    maxWidth: 500,
  },
  btn: {
    alignSelf: 'flex-start',
    minWidth: 140,
  },
  chatWrapper: {
    display: 'flex',
    flexDirection: 'column',
    background: 'var(--bg-surface)',
    border: '1px solid var(--border)',
    borderRadius: 12,
    overflow: 'hidden',
  },
  chatHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '12px 18px',
    borderBottom: '1px solid var(--border-subtle)',
    background: 'var(--bg-elevated)',
  },
  chatHeaderLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: 12,
  },
  chatHeaderRight: {
    display: 'flex',
    alignItems: 'center',
    gap: 8,
  },
  chatBadge: {
    fontSize: 11,
    fontWeight: 700,
    color: 'var(--accent-red)',
    letterSpacing: '0.1em',
  },
  timerBadge: {
    fontSize: 11,
    fontWeight: 700,
    color: 'var(--text-muted)',
    letterSpacing: '0.05em',
    fontVariantNumeric: 'tabular-nums',
  },
  listeningBadge: {
    display: 'flex',
    alignItems: 'center',
    gap: 6,
    fontSize: 11,
    fontWeight: 700,
    color: 'var(--accent-red)',
    letterSpacing: '0.05em',
  },
  listeningDot: {
    width: 8,
    height: 8,
    borderRadius: '50%',
    background: 'var(--accent-red)',
    animation: 'pulse 1s ease-in-out infinite',
    display: 'inline-block',
  },
  speakerBtnSmall: {
    background: 'transparent',
    border: '1px solid var(--border)',
    borderRadius: 6,
    padding: '4px 8px',
    fontSize: 15,
    cursor: 'pointer',
    color: 'var(--text-primary)',
    lineHeight: 1,
    transition: 'border-color 0.15s',
  },
  resetBtn: {
    background: 'transparent',
    color: 'var(--text-muted)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    padding: '5px 14px',
    fontSize: 12,
    cursor: 'pointer',
    transition: 'color 0.15s, border-color 0.15s',
  },
  chatLog: {
    padding: '16px',
    display: 'flex',
    flexDirection: 'column',
    gap: 12,
    maxHeight: '50vh',
    overflowY: 'auto',
  },
  message: {
    borderRadius: 10,
    padding: '12px 16px',
    maxWidth: '88%',
  },
  messageCoach: {
    background: 'var(--bg-surface)',
    border: '1px solid var(--border-subtle)',
    alignSelf: 'flex-start',
  },
  messageUser: {
    background: 'var(--bg-elevated)',
    border: '1px solid var(--border)',
    alignSelf: 'flex-end',
  },
  messageLabel: {
    fontSize: 10,
    fontWeight: 700,
    color: 'var(--text-muted)',
    letterSpacing: '0.1em',
    marginBottom: 6,
  },
  messageBody: {
    fontSize: 14,
    color: 'var(--text-primary)',
    lineHeight: 1.65,
    whiteSpace: 'pre-wrap',
    wordBreak: 'break-word',
  },
  cursor: {
    color: 'var(--accent-violet)',
    animation: 'blink 1s step-end infinite',
    fontWeight: 'bold',
  },
  inputRow: {
    display: 'flex',
    gap: 10,
    padding: '14px 16px',
    borderTop: '1px solid var(--border-subtle)',
    background: 'var(--bg-elevated)',
    alignItems: 'center',
  },
  chatInput: {
    flex: 1,
    borderRadius: 8,
  },
  chatInputListening: {
    borderColor: 'var(--accent-red)',
    outline: '1px solid var(--accent-red)',
  },
  micBtn: {
    width: 40,
    height: 40,
    borderRadius: '50%',
    border: 'none',
    background: 'var(--border)',
    color: '#fff',
    fontSize: 16,
    cursor: 'pointer',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    transition: 'background 0.15s',
    flexShrink: 0,
    lineHeight: 1,
  },
  micBtnActive: {
    background: 'var(--accent-red)',
    animation: 'micRing 1s ease-in-out infinite',
  },
  sendBtn: {
    minWidth: 80,
    padding: '10px 18px',
  },
};
