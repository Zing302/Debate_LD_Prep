import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import './index.css';

import Sidebar from './components/Sidebar';
import ScoutPanel from './components/ScoutPanel';
import CaseBuilderPanel from './components/CaseBuilderPanel';
import StrategyPanel from './components/StrategyPanel';
import JudgePanel from './components/JudgePanel';
import DrillPanel from './components/DrillPanel';
import TopicAnalysisPanel from './components/TopicAnalysisPanel';
import BlockLibraryPanel from './components/BlockLibraryPanel';
import ShellGeneratorPanel from './components/ShellGeneratorPanel';
import PhilosophyCoachPanel from './components/PhilosophyCoachPanel';
import PostRoundDebriefPanel from './components/PostRoundDebriefPanel';

function App() {
  return (
    <BrowserRouter>
      <div style={styles.layout}>
        <Sidebar />
        <main style={styles.main}>
          <Routes>
            <Route path="/" element={<Navigate to="/scout" replace />} />
            <Route path="/scout"      element={<ScoutPanel />} />
            <Route path="/build-case" element={<CaseBuilderPanel />} />
            <Route path="/strategy"   element={<StrategyPanel />} />
            <Route path="/judge"      element={<JudgePanel />} />
            <Route path="/drill"      element={<DrillPanel />} />
            <Route path="/topic-analysis" element={<TopicAnalysisPanel />} />
            <Route path="/blocks"         element={<BlockLibraryPanel />} />
            <Route path="/shells"         element={<ShellGeneratorPanel />} />
            <Route path="/philosophy"     element={<PhilosophyCoachPanel />} />
            <Route path="/debrief"        element={<PostRoundDebriefPanel />} />
            {/* Catch-all */}
            <Route path="*" element={<Navigate to="/scout" replace />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

const styles = {
  layout: {
    display: 'flex',
    minHeight: '100vh',
    width: '100%',
    background: 'var(--bg-base)',
  },
  main: {
    flex: 1,
    overflowY: 'auto',
    minWidth: 0,
  },
};

export default App;
