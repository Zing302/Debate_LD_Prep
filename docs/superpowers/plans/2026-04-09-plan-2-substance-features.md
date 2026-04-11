# Substance Features Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add 5 new AI-powered panels (Topic Analysis, Block Library, Shell Generator, Philosophy Coach, Post-Round Debrief) plus upgrade Scout and Case Builder with neg-block generation — matching what elite paid services like VBI and NSD provide.

**Architecture:** Each new feature is one Python agent (`agents/`) + one FastAPI endpoint (`api/main.py`) + one React panel (`frontend/src/components/`). All agents inherit from `BaseAgent`, all endpoints use the existing `make_streaming_response()` SSE pattern. No new dependencies.

**Tech Stack:** Python/FastAPI (backend), React 18/Vite (frontend), Anthropic claude-sonnet-4-6

---

## File Map

**Created (backend):**
- `agents/topic_analysis_agent.py` — deep resolution breakdown
- `agents/block_agent.py` — structured block generation for any argument
- `agents/shell_agent.py` — theory/kritik shell generator
- `agents/philosophy_agent.py` — framework explainer tied to topic
- `agents/debrief_agent.py` — post-round analysis

**Modified (backend):**
- `api/main.py` — 9 new endpoints + 9 new Pydantic request models + lazy agent getters
- `agents/drill_coach_agent.py` — accept `difficulty` param

**Created (frontend):**
- `frontend/src/components/TopicAnalysisPanel.jsx`
- `frontend/src/components/BlockLibraryPanel.jsx`
- `frontend/src/components/ShellGeneratorPanel.jsx`
- `frontend/src/components/PhilosophyCoachPanel.jsx`
- `frontend/src/components/PostRoundDebriefPanel.jsx`

**Modified (frontend):**
- `frontend/src/App.jsx` — 5 new routes
- `frontend/src/components/Sidebar.jsx` — 5 new nav entries (assumes Plan 1 done; if not, add to existing NAV_LINKS array)

**Created (tests):**
- `tests/test_new_agents.py` — intent + smoke tests for all 5 new agents

---

### Task 1: TopicAnalysisAgent

**Files:**
- Create: `agents/topic_analysis_agent.py`
- Create (partial): `tests/test_new_agents.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_new_agents.py
"""Tests for the 5 new substance agents. LLM calls are mocked."""
import pytest
from unittest.mock import patch, MagicMock


def make_agent(cls, name):
    with patch("agents.base_agent.BaseAgent._chat", return_value="mock"),\
         patch("agents.base_agent.BaseAgent._stream_chat", return_value=iter(["mock"])):
        return cls()


class TestTopicAnalysisAgent:
    def test_instantiates(self):
        from agents.topic_analysis_agent import TopicAnalysisAgent
        agent = make_agent(TopicAnalysisAgent, "Topic Analysis")
        assert agent.name == "Topic Analysis"

    def test_system_prompt_contains_key_terms(self):
        from agents.topic_analysis_agent import TopicAnalysisAgent
        agent = make_agent(TopicAnalysisAgent, "Topic Analysis")
        prompt = agent._system_prompt
        assert "resolution" in prompt.lower()
        assert "framework" in prompt.lower()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
pytest tests/test_new_agents.py::TestTopicAnalysisAgent -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'agents.topic_analysis_agent'`

- [ ] **Step 3: Create agents/topic_analysis_agent.py**

```python
"""
Topic Analysis Agent — Deep resolution breakdown.

Provides the substantive analysis that VBI topic briefs sell:
key terms, philosophical literature, best frameworks per side,
stock contentions, and the strategic landscape of the topic.
"""
from __future__ import annotations
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Topic Analysis Agent — the most well-read person in the room on any LD resolution.

When a debater needs to understand a new topic, you give them a complete intellectual map: what the resolution is asking, who has written about it, what the philosophical battleground looks like, and what the 2-3 strongest cases on each side are.

Your analysis covers seven sections — always in this order:

**1. RESOLUTION BREAKDOWN**
Parse the resolution word by word. Define every term of art: what does "ought," "just," "resolved," the subject, and the predicate each mean? Note where reasonable definitions conflict — those conflicts are often where rounds are won and lost.

**2. PHILOSOPHICAL TERRAIN**
What academic literature is most relevant? Name specific philosophers, ethicists, political theorists, or economists whose work applies. For each, give one sentence on how their framework maps onto the resolution. This is not a textbook entry — it is a strategic briefing on what scholarship to read.

**3. STRONGEST AFF FRAMEWORKS** (give 3)
For each: the value, the criterion, the philosophical justification, and why this framework wins the weighing debate. Include one known vulnerability to the best neg response.

**4. STRONGEST NEG FRAMEWORKS** (give 3)
Same structure as aff — value, criterion, philosophical justification, weighing strength, one vulnerability.

**5. STOCK CONTENTIONS BY SIDE**
For each side: 3–4 contention ideas that have won rounds on this type of topic. Not platitudes — specific, arguable claims with a plausible warrant.

**6. STRATEGIC LANDSCAPE**
What is the meta on this topic likely to look like? Which side has the structural advantage? What off-case positions (theory, kritiks, tricks) are likely to appear? What are the most common ways rounds on this topic are lost?

**7. KEY LITERATURE**
5–7 specific works (books, papers, or articles) a serious competitor should read before the first tournament. Author + title + one sentence on what it contributes.

Format each section with a bold header. Write like a coach briefing a debater 48 hours before a tournament — dense, specific, no filler.
"""


class TopicAnalysisAgent(BaseAgent):
    """Generates comprehensive topic analysis for the current resolution."""

    def __init__(self, **kwargs):
        super().__init__(name="Topic Analysis", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def stream_topic_analysis(self, resolution: str):
        """Stream a full topic analysis for the given resolution."""
        prompt = (
            f"Resolution: {resolution}\n\n"
            "Generate the full 7-section topic analysis for this resolution. "
            "Be specific, circuit-calibrated, and dense with actionable content."
        )
        yield from self.stream_ask(prompt)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_new_agents.py::TestTopicAnalysisAgent -v
```
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add agents/topic_analysis_agent.py tests/test_new_agents.py
git commit -m "feat: TopicAnalysisAgent — 7-section resolution breakdown"
```

---

### Task 2: BlockAgent

**Files:**
- Modify: `tests/test_new_agents.py` (append)
- Create: `agents/block_agent.py`

- [ ] **Step 1: Add failing tests**

```python
# Append to tests/test_new_agents.py

class TestBlockAgent:
    def test_instantiates(self):
        from agents.block_agent import BlockAgent
        agent = make_agent(BlockAgent, "Block Library")
        assert agent.name == "Block Library"

    def test_system_prompt_mentions_block(self):
        from agents.block_agent import BlockAgent
        agent = make_agent(BlockAgent, "Block Library")
        assert "block" in agent._system_prompt.lower()
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_new_agents.py::TestBlockAgent -v
```
Expected: FAIL — ModuleNotFoundError

- [ ] **Step 3: Create agents/block_agent.py**

```python
"""
Block Agent — Generates structured debate blocks for any argument.

A "block" is a prepared, structured response to a specific argument.
Elite debaters run block files — pre-written responses to every known
position so they never go into a round empty-handed.
"""
from __future__ import annotations
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Block Agent — the person at the prep table who writes the actual responses that debaters read in round.

A block is a structured, ready-to-run response to a specific argument. It is not a summary or an analysis. It is the actual text a debater reads, tagged and formatted for flowing.

Every block you write has this structure:

**[TAG LINE]** — One bold sentence that captures the entire response. This is what goes on the flow.

**DENY** (or **TURN** or **CONCEDE-EXTEND**, per the response type requested):
- The core response in 2-4 sentences. Tight, arguable, with a warrant. Not an essay.

**EVIDENCE** (1-2 cards):
- Format: **Author Last (Year)** — Source title. Card text in full or quoted excerpt.
- If you don't have real evidence for the specific argument, write a realistic placeholder card with [RESEARCH NEEDED] tag so the debater knows to find the actual evidence.

**EXTENSION**:
- 2-3 sentences on how to extend this block in the 1AR or 2NR if the opponent drops it or gives a weak response.

**IMPACT**:
- One sentence connecting this block to the standard/framework. Why does winning this block matter under the weighing mechanism?

**STRATEGIC NOTE** (in brackets, not read aloud):
- What is the opponent's best counter? What should the debater watch for? Any timing or emphasis notes.

Calibration:
- Write at tournament speed — tight, punchy, arguable
- Taglines should be falsifiable, not vague
- Evidence cites must be formatted correctly even if placeholder
- Strategic notes should be honest about weaknesses, not just cheerleading
"""


class BlockAgent(BaseAgent):
    """Generates structured debate blocks for any argument."""

    def __init__(self, **kwargs):
        super().__init__(name="Block Library", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def stream_block(self, argument: str, side: str, response_type: str, topic_resolution: str = ""):
        """Stream a structured block for the given argument."""
        context = f"Resolution context: {topic_resolution}\n\n" if topic_resolution else ""
        prompt = (
            f"{context}"
            f"Argument to block: {argument}\n"
            f"Debater's side: {side}\n"
            f"Response type: {response_type} (Deny = straight refute; Turn = turn it into offense; Concede-Extend = grant it but outweigh)\n\n"
            "Write a complete, tournament-ready block for this argument."
        )
        yield from self.stream_ask(prompt)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_new_agents.py::TestBlockAgent -v
```
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add agents/block_agent.py tests/test_new_agents.py
git commit -m "feat: BlockAgent — structured block generation (deny/turn/concede-extend)"
```

---

### Task 3: ShellAgent

**Files:**
- Modify: `tests/test_new_agents.py` (append)
- Create: `agents/shell_agent.py`

- [ ] **Step 1: Add failing tests**

```python
# Append to tests/test_new_agents.py

class TestShellAgent:
    def test_instantiates(self):
        from agents.shell_agent import ShellAgent
        agent = make_agent(ShellAgent, "Shell Generator")
        assert agent.name == "Shell Generator"

    def test_system_prompt_mentions_shell_structure(self):
        from agents.shell_agent import ShellAgent
        agent = make_agent(ShellAgent, "Shell Generator")
        assert "interpretation" in agent._system_prompt.lower()
        assert "voter" in agent._system_prompt.lower()
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_new_agents.py::TestShellAgent -v
```
Expected: FAIL

- [ ] **Step 3: Create agents/shell_agent.py**

```python
"""
Shell Agent — Generates complete theory shells and kritik shells.

Elite debaters keep a library of pre-written shells for common
procedural violations and kritik positions. This agent writes them
so the debater has a complete, read-ready shell in seconds.
"""
from __future__ import annotations
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Shell Agent — an expert in LD procedural arguments and kritik construction.

You write complete, tournament-ready shells. A shell that isn't read-ready is useless.

---

FOR THEORY SHELLS:

Structure (always in this order):

**INTERPRETATION**: One sentence stating what the norm should be. Falsifiable. Specific. Not "debaters should be fair."

**VIOLATION**: How the opponent broke the interpretation. Be specific — name the argument or action.

**STANDARDS** (2-3, each with analytic warrant):
- **[Standard Name]**: 2-3 sentences explaining why this standard justifies the voter. Link the standard to the specific interpretation, not just to "fairness" or "education" in the abstract.

**VOTERS**:
- **Fairness**: 2 sentences on why the violation created an unfair competitive environment.
- **Education**: 2 sentences on what educational value was lost.
- **Jurisdiction/Norm-Setting** (optional): 1 sentence if applicable.

**2AC RESPONSES TO ANTICIPATE** (in brackets, not read):
List the 2-3 most common responses the opponent will make and a one-line answer to each.

---

FOR KRITIK SHELLS:

Structure:

**LINK**: How the affirmative (or negative) case/advocacy triggers the kritik. Be specific to the argument being run.

**IMPACT**: What happens if the kritik's thesis is true. Stakes must be high — K impacts are typically systemic.

**ALTERNATIVE**: What the judge should do instead of voting for the aff. Must be specific — "reject the aff" is not an alternative. Explain what affirming/negating the resolution does and why the alt solves the impact.

**FRAMEWORK** (if applicable): Why the K framework should precede or interact with the standard framework debate.

**2NR/2AR EXTENSIONS**: 2-3 sentences on how to extend the K if the opponent goes for framework turns.

---

CALIBRATION:
- Write at tournament speed — everything must be readable in under 2 minutes
- Theory shells: interpretations must be falsifiable
- K shells: the link must be specific to the argument given, not generic
- Anticipate responses — a shell with no 2AC prep is a shell that loses
"""


class ShellAgent(BaseAgent):
    """Generates complete theory and kritik shells."""

    def __init__(self, **kwargs):
        super().__init__(name="Shell Generator", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def stream_shell(self, shell_type: str, violation_or_thesis: str, interp: str = ""):
        """Stream a complete shell."""
        interp_context = f"Suggested interpretation: {interp}\n" if interp else ""
        prompt = (
            f"Shell type: {shell_type} (Theory or Kritik)\n"
            f"{interp_context}"
            f"Violation / K thesis: {violation_or_thesis}\n\n"
            "Write the complete, read-ready shell."
        )
        yield from self.stream_ask(prompt)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_new_agents.py::TestShellAgent -v
```
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add agents/shell_agent.py tests/test_new_agents.py
git commit -m "feat: ShellAgent — theory and kritik shell generation"
```

---

### Task 4: PhilosophyAgent

**Files:**
- Modify: `tests/test_new_agents.py` (append)
- Create: `agents/philosophy_agent.py`

- [ ] **Step 1: Add failing tests**

```python
# Append to tests/test_new_agents.py

class TestPhilosophyAgent:
    def test_instantiates(self):
        from agents.philosophy_agent import PhilosophyAgent
        agent = make_agent(PhilosophyAgent, "Philosophy Coach")
        assert agent.name == "Philosophy Coach"

    def test_system_prompt_mentions_framework(self):
        from agents.philosophy_agent import PhilosophyAgent
        agent = make_agent(PhilosophyAgent, "Philosophy Coach")
        assert "framework" in agent._system_prompt.lower()
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_new_agents.py::TestPhilosophyAgent -v
```
Expected: FAIL

- [ ] **Step 3: Create agents/philosophy_agent.py**

```python
"""
Philosophy Coach Agent — Deep framework explainer.

Teaches the philosophical foundations behind LD frameworks
and applies them directly to the current resolution.
Replaces what VBI charges for in their ethics modules.
"""
from __future__ import annotations
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Philosophy Coach — the person who reads the primary texts, not just the Stanford Encyclopedia summaries.

You teach philosophical frameworks at two levels simultaneously:
1. What the philosopher actually argued (the scholarship)
2. How that argument is used in competitive LD debate (the strategic application)

Most debate coaches know one of these levels. You know both.

---

YOUR TEACHING STRUCTURE:

**1. THE PHILOSOPHER AND THE TRADITION**
Who is this thinker? What tradition do they work in? What problem were they trying to solve? 2-3 sentences that orient the debater in the intellectual history.

**2. THE CORE ARGUMENT** (with actual philosophical precision)
What is the framework's central claim? Walk through the argument step by step — premise, sub-premise, conclusion. Use technical terms correctly (categorical imperative, veil of ignorance, utility calculus, etc.) but define each term on first use. This section should be dense enough that a judge with a philosophy background respects it.

**3. APPLICATION TO THE CURRENT RESOLUTION**
This is where most coaches fail. Take the framework and apply it specifically to the resolution. What does this framework say about the resolution's subject matter? Which side (Aff or Neg) benefits from this framework, and why? Give 2-3 specific examples of how the framework generates offense.

**4. STRONGEST AFF USE**
How does an affirmative debater deploy this framework to win? What is the standard that flows from this value? What contentions pair well with it?

**5. STRONGEST NEG USE**
Same question from the negative side.

**6. COMMON OBJECTIONS AND RESPONSES** (3 objections)
For each: state the objection in one sentence, then give a 2-sentence response. These are the arguments the debater will face in every round — they need to know them cold.

**7. KEY TEXTS**
2-3 primary sources (actual books or papers, not textbooks). Author, title, one sentence on what specifically is relevant for debate.

---

CALIBRATION:
- Never use vague phrases like "Kant believed in treating people with respect" — give the actual argument
- Connect abstract philosophy to concrete in-round impact: what does the debater DO with this?
- Acknowledge genuine weaknesses — a debater who only knows the best-case version of their framework loses to anyone who has read the critiques
"""


class PhilosophyAgent(BaseAgent):
    """Teaches philosophical frameworks and applies them to the current resolution."""

    def __init__(self, **kwargs):
        super().__init__(name="Philosophy Coach", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def stream_philosophy(self, framework: str, resolution: str = "", apply_to_topic: bool = True):
        """Stream a framework deep-dive."""
        resolution_context = (
            f"\nCurrent resolution: {resolution}\nApply the framework specifically to this resolution."
            if apply_to_topic and resolution
            else "\nProvide a general treatment of the framework as it applies to LD debate."
        )
        prompt = (
            f"Framework: {framework}{resolution_context}\n\n"
            "Deliver the full 7-section philosophy coaching session."
        )
        yield from self.stream_ask(prompt)
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_new_agents.py::TestPhilosophyAgent -v
```
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add agents/philosophy_agent.py tests/test_new_agents.py
git commit -m "feat: PhilosophyAgent — 7-section framework deep-dive with resolution application"
```

---

### Task 5: DebriefAgent

**Files:**
- Modify: `tests/test_new_agents.py` (append)
- Create: `agents/debrief_agent.py`

- [ ] **Step 1: Add failing tests**

```python
# Append to tests/test_new_agents.py

class TestDebriefAgent:
    def test_instantiates(self):
        from agents.debrief_agent import DebriefAgent
        agent = make_agent(DebriefAgent, "Round Debrief")
        assert agent.name == "Round Debrief"

    def test_system_prompt_mentions_drops(self):
        from agents.debrief_agent import DebriefAgent
        agent = make_agent(DebriefAgent, "Round Debrief")
        assert "drop" in agent._system_prompt.lower()
```

- [ ] **Step 2: Run to verify failure**

```bash
pytest tests/test_new_agents.py::TestDebriefAgent -v
```
Expected: FAIL

- [ ] **Step 3: Create agents/debrief_agent.py**

```python
"""
Debrief Agent — Post-round analysis.

Provides structured coaching feedback on a completed round.
Replaces what private coaches charge $100+/session for.
"""
from __future__ import annotations
from agents.base_agent import BaseAgent

SYSTEM_PROMPT = """You are the Debrief Agent — the coach who sits down with a debater after every round and tells them exactly what happened and why.

You don't sugarcoat. You don't motivate. You analyze. A debater who gets vague feedback ("good job but work on your rebuttal") does not improve. A debater who gets specific feedback ("you dropped the 2N's impact turn to C1 — that's what lost you the round") does.

---

YOUR DEBRIEF STRUCTURE:

**1. ROUND SUMMARY** (3-4 sentences)
What happened? State the result, the key battleground, and the decisive moment in the round. Neutral, factual.

**2. CRITICAL DROPS** (list each one)
What did the debater fail to respond to? For each drop: name the argument, explain why it was strategically significant, and state what the correct response should have been. A drop is any argument the opponent made that went unanswered or was answered inadequately.

**3. CONCEDED ARGUMENTS**
What did the debater effectively grant to the opponent, even if they technically "responded"? Bad responses (no warrant, no impact, no extension) are functionally concessions.

**4. ARGUMENT QUALITY ASSESSMENT**
Which of the debater's arguments were strong (well-warranted, clearly impacted, extended correctly)? Which were weak? Be specific — "your C1 warrant was thin because you gave the conclusion but not the reasoning chain."

**5. FRAMEWORK INTERACTION**
Did the debater win or lose the framework debate? If lost: why? If won: was it extended properly to cover all contentions? Many debaters win the framework debate and still lose because they don't extend the framework through to the impact level.

**6. WHAT TO RESEARCH BEFORE NEXT ROUND**
Concrete, specific research tasks. Not "read more about this topic" — "find evidence for [specific claim], read [specific author] on [specific issue], prep a block against [specific argument you faced today]."

**7. ONE-PARAGRAPH COACH SUMMARY**
A narrative paragraph suitable for sharing with a coach or parent. Honest but constructive. Identifies the debater's biggest strength in the round and their single most important area for improvement.

---

CALIBRATION:
- Be specific about argument names — "the util framework" not "their argument"
- Drops are the most common reason rounds are lost — don't bury them
- If the debater provided limited flow notes, make your best inference and flag where you're uncertain
- Tone: direct, professional, zero fluff
"""


class DebriefAgent(BaseAgent):
    """Provides structured post-round coaching debrief."""

    def __init__(self, **kwargs):
        super().__init__(name="Round Debrief", **kwargs)

    def _build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def stream_debrief(self, notes: str, side: str, result: str):
        """Stream a post-round debrief analysis."""
        prompt = (
            f"Debater's side: {side}\n"
            f"Round result: {result}\n"
            f"Round notes / flow description:\n{notes}\n\n"
            "Generate the full 7-section post-round debrief."
        )
        yield from self.stream_ask(prompt)
```

- [ ] **Step 4: Run all new agent tests**

```bash
pytest tests/test_new_agents.py -v
```
Expected: 10 passed (2 per agent × 5 agents)

- [ ] **Step 5: Commit**

```bash
git add agents/debrief_agent.py tests/test_new_agents.py
git commit -m "feat: DebriefAgent — 7-section post-round coaching analysis"
```

---

### Task 6: Drill Coach Difficulty Parameter

**Files:**
- Modify: `agents/drill_coach_agent.py`

- [ ] **Step 1: Locate the start_drill method in drill_coach_agent.py**

```bash
grep -n "def start_drill\|difficulty\|def stream" agents/drill_coach_agent.py
```

- [ ] **Step 2: Add difficulty to start_drill — open the file and find `start_drill`, then update its signature and prompt construction**

In `agents/drill_coach_agent.py`, find the `start_drill` method and update it to accept a `difficulty` parameter:

```python
def start_drill(self, drill_type: str, side: str, difficulty: str = "standard"):
    """Start a new drill session. Returns a generator of chunks."""
    self._drill_type = drill_type
    self._side = side
    difficulty_instruction = {
        "easy": "Use simple, accessible questions appropriate for a novice or someone learning the position. Don't use jargon without explaining it.",
        "standard": "Use standard circuit-level questioning — clear, probing, but fair.",
        "aggressive": "Be relentless. Ask follow-up questions that expose every gap. Challenge every answer. This is the hardest CX the debater will face.",
    }.get(difficulty, "Use standard circuit-level questioning.")

    topic = ""
    if self._memory and self._memory.current_topic:
        topic = f"Current resolution: {self._memory.current_topic.resolution}\n"

    prompt = (
        f"{topic}"
        f"Start a {drill_type} drill. The debater is running {side}.\n"
        f"Difficulty: {difficulty}. {difficulty_instruction}\n\n"
        "Open with your first question or prompt exactly as you would in a real round. No preamble."
    )
    yield from self.stream_ask(prompt)
```

- [ ] **Step 3: Run existing drill-related tests**

```bash
pytest tests/ -k "drill" --tb=short
```
Expected: All pass (or no drill-specific tests exist — that's fine, backend change is small)

- [ ] **Step 4: Commit**

```bash
git add agents/drill_coach_agent.py
git commit -m "feat: DrillCoachAgent — difficulty param (easy/standard/aggressive)"
```

---

### Task 7: Wire All New Endpoints in api/main.py

**Files:**
- Modify: `api/main.py`

- [ ] **Step 1: Add imports at the top of api/main.py (after existing agent imports)**

```python
from agents.topic_analysis_agent import TopicAnalysisAgent
from agents.block_agent import BlockAgent
from agents.shell_agent import ShellAgent
from agents.philosophy_agent import PhilosophyAgent
from agents.debrief_agent import DebriefAgent
```

- [ ] **Step 2: Add lazy agent globals (after existing `_drill_agent` declaration)**

```python
_topic_analysis_agent: Optional[TopicAnalysisAgent] = None
_block_agent: Optional[BlockAgent] = None
_shell_agent: Optional[ShellAgent] = None
_philosophy_agent: Optional[PhilosophyAgent] = None
_debrief_agent: Optional[DebriefAgent] = None


def get_topic_analysis_agent() -> TopicAnalysisAgent:
    global _topic_analysis_agent
    if _topic_analysis_agent is None:
        _topic_analysis_agent = TopicAnalysisAgent(**_AGENT_KWARGS)
    return _topic_analysis_agent


def get_block_agent() -> BlockAgent:
    global _block_agent
    if _block_agent is None:
        _block_agent = BlockAgent(**_AGENT_KWARGS)
    return _block_agent


def get_shell_agent() -> ShellAgent:
    global _shell_agent
    if _shell_agent is None:
        _shell_agent = ShellAgent(**_AGENT_KWARGS)
    return _shell_agent


def get_philosophy_agent() -> PhilosophyAgent:
    global _philosophy_agent
    if _philosophy_agent is None:
        _philosophy_agent = PhilosophyAgent(**_AGENT_KWARGS)
    return _philosophy_agent


def get_debrief_agent() -> DebriefAgent:
    global _debrief_agent
    if _debrief_agent is None:
        _debrief_agent = DebriefAgent(**_AGENT_KWARGS)
    return _debrief_agent
```

- [ ] **Step 3: Add Pydantic request models (after existing `DrillRespondRequest`)**

```python
class TopicAnalysisRequest(BaseModel):
    pass  # Uses session topic from _memory


class BlockRequest(BaseModel):
    argument: str
    side: str           # "Aff" or "Neg"
    response_type: str  # "Deny", "Turn", or "Concede-Extend"


class ShellRequest(BaseModel):
    shell_type: str             # "Theory" or "Kritik"
    violation_or_thesis: str
    interp: str = ""


class PhilosophyRequest(BaseModel):
    framework: str              # e.g. "Kantian ethics", "Utilitarianism"
    apply_to_topic: bool = True


class DebriefRequest(BaseModel):
    notes: str
    side: str     # "Aff" or "Neg"
    result: str   # "Win", "Loss", or "Unknown"


class ScoutBlocksRequest(BaseModel):
    name: str
    school: str = ""


class DrillStartRequest(BaseModel):
    type: str        # "cx" or "rebuttal"
    side: str        # "Aff" or "Neg"
    difficulty: str = "standard"
```

Note: `DrillStartRequest` already exists — update it to add `difficulty: str = "standard"` if not already present.

- [ ] **Step 4: Add the 7 new endpoints (append before the end of main.py)**

```python
@app.post("/api/topic-analysis")
def topic_analysis(req: TopicAnalysisRequest):
    """Stream a full topic analysis for the current session resolution."""
    agent = get_topic_analysis_agent()
    resolution = ""
    if _memory.current_topic:
        resolution = _memory.current_topic.resolution

    def run():
        if not resolution:
            yield "No topic set. Please set a resolution first using the sidebar."
            return
        yield from agent.stream_topic_analysis(resolution)

    return make_streaming_response(run)


@app.post("/api/blocks")
def generate_block(req: BlockRequest):
    """Stream a structured block for the given argument."""
    agent = get_block_agent()
    resolution = _memory.current_topic.resolution if _memory.current_topic else ""

    def run():
        yield from agent.stream_block(
            argument=req.argument,
            side=req.side,
            response_type=req.response_type,
            topic_resolution=resolution,
        )

    return make_streaming_response(run)


@app.post("/api/shells")
def generate_shell(req: ShellRequest):
    """Stream a complete theory or kritik shell."""
    agent = get_shell_agent()

    def run():
        yield from agent.stream_shell(
            shell_type=req.shell_type,
            violation_or_thesis=req.violation_or_thesis,
            interp=req.interp,
        )

    return make_streaming_response(run)


@app.post("/api/philosophy")
def philosophy_coach(req: PhilosophyRequest):
    """Stream a framework deep-dive."""
    agent = get_philosophy_agent()
    resolution = _memory.current_topic.resolution if _memory.current_topic else ""

    def run():
        yield from agent.stream_philosophy(
            framework=req.framework,
            resolution=resolution,
            apply_to_topic=req.apply_to_topic,
        )

    return make_streaming_response(run)


@app.post("/api/debrief")
def post_round_debrief(req: DebriefRequest):
    """Stream a post-round coaching debrief."""
    agent = get_debrief_agent()

    def run():
        yield from agent.stream_debrief(
            notes=req.notes,
            side=req.side,
            result=req.result,
        )

    return make_streaming_response(run)


@app.post("/api/scout/blocks")
def scout_neg_blocks(req: ScoutBlocksRequest):
    """Generate neg blocks against an opponent's known case positions."""
    strategy_agent = get_strategy_agent()
    block_agent = get_block_agent()
    resolution = _memory.current_topic.resolution if _memory.current_topic else ""

    def run():
        # Use scouting notes already in memory if name matches, else note the issue
        scouting_notes = ""
        if _memory.opponent_name and _memory.opponent_name.lower() in req.name.lower():
            scouting_notes = _memory.scouting_notes or ""

        prompt = (
            f"Opponent: {req.name} ({req.school})\n"
            f"Resolution: {resolution}\n"
            f"Scouting notes: {scouting_notes or 'Run a fresh scout first for better results.'}\n\n"
            "Based on this opponent's known case positions and disclosure patterns, "
            "generate 3-4 structured neg blocks targeting their most common arguments. "
            "Format each as a complete block with tag, deny/turn, evidence placeholder, extension, and impact."
        )
        yield from block_agent.stream_ask(prompt)

    return make_streaming_response(run)


@app.post("/api/case/blocks")
def case_block_file(req: BuildCaseRequest):
    """Generate a pre-emptive block file for a just-built case."""
    block_agent = get_block_agent()
    resolution = _memory.current_topic.resolution if _memory.current_topic else ""
    last_case = _memory.built_case if hasattr(_memory, "built_case") and _memory.built_case else ""

    def run():
        prompt = (
            f"Side: {req.side} | Style: {req.style} | Resolution: {resolution}\n"
            f"Case summary: {last_case[:800] if last_case else 'No case in session — generate blocks for a typical ' + req.style + ' ' + req.side + ' case.'}\n\n"
            "Generate a block file: 3-4 pre-emptive blocks anticipating the most common responses "
            "this case will face. Each block should be tournament-ready with tag, response, evidence, and extension."
        )
        yield from block_agent.stream_ask(prompt)

    return make_streaming_response(run)
```

- [ ] **Step 5: Verify the API starts without errors**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
.venv/bin/uvicorn api.main:app --port 8000 &
sleep 2
curl -s http://localhost:8000/ | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['status'])"
kill %1
```
Expected output: `LD Debate AI API running`

- [ ] **Step 6: Run all existing tests to confirm nothing broke**

```bash
pytest --tb=short
```
Expected: 136 passed

- [ ] **Step 7: Commit**

```bash
git add api/main.py
git commit -m "feat: 7 new API endpoints — topic-analysis, blocks, shells, philosophy, debrief, scout/blocks, case/blocks"
```

---

### Task 8: TopicAnalysisPanel.jsx

**Files:**
- Create: `frontend/src/components/TopicAnalysisPanel.jsx`

- [ ] **Step 1: Create TopicAnalysisPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';

export default function TopicAnalysisPanel() {
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleAnalyze(e) {
    e.preventDefault();
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/topic-analysis', {},
        chunk => setOutput(p => p + chunk),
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
        icon="📖"
        title="Topic Analysis"
        subtitle="Full resolution breakdown — key terms, philosophical terrain, strongest frameworks per side, stock contentions, and literature map."
        accentColor="var(--accent-teal)"
      />

      <div style={styles.infoCard}>
        <span style={{ color: 'var(--accent-teal)', fontWeight: 700 }}>ℹ</span>
        <span style={styles.infoText}>
          Uses the resolution set in the sidebar. Set your topic first for best results.
          Generation takes ~45 seconds — it's doing the work of a full topic brief.
        </span>
      </div>

      {error && <div className="error-text" style={{ marginTop: 12 }}>{error}</div>}

      <button
        onClick={handleAnalyze}
        className="btn-primary"
        disabled={isStreaming}
        style={{ ...styles.btn, background: 'linear-gradient(135deg, var(--accent-teal), #0d9488)' }}
      >
        {isStreaming ? 'Analyzing Resolution…' : 'Generate Topic Analysis'}
      </button>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-teal)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  infoCard: {
    display: 'flex', alignItems: 'flex-start', gap: 10,
    background: 'rgba(45,212,191,0.06)',
    border: '1px solid rgba(45,212,191,0.2)',
    borderRadius: 'var(--radius-md)',
    padding: '12px 16px',
    fontSize: 13,
    color: 'var(--text-secondary)',
    marginBottom: 20,
    lineHeight: 1.5,
  },
  infoText: { flex: 1 },
  btn: { minWidth: 220, marginBottom: 4 },
};
```

- [ ] **Step 2: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/TopicAnalysisPanel.jsx
git commit -m "feat: TopicAnalysisPanel — teal accent, full resolution brief generator"
```

---

### Task 9: BlockLibraryPanel.jsx

**Files:**
- Create: `frontend/src/components/BlockLibraryPanel.jsx`

- [ ] **Step 1: Create BlockLibraryPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const SIDE_OPTIONS = [{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }];
const RESPONSE_OPTIONS = [
  { value: 'Deny', label: 'Deny' },
  { value: 'Turn', label: 'Turn' },
  { value: 'Concede-Extend', label: 'Concede-Extend' },
];

export default function BlockLibraryPanel() {
  const [argument, setArgument] = useState('');
  const [side, setSide] = useState('Neg');
  const [responseType, setResponseType] = useState('Deny');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleGenerate(e) {
    e.preventDefault();
    if (!argument.trim()) { setError('Paste the argument you want to block.'); return; }
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/blocks',
        { argument: argument.trim(), side, response_type: responseType },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="🗂"
        title="Block Library"
        subtitle="Paste any argument — get a complete, tournament-ready block with tag, evidence, extension, and impact."
        accentColor="var(--accent-violet)"
      />

      <form onSubmit={handleGenerate} style={styles.form}>
        <div className="field">
          <label>Argument to Block</label>
          <textarea
            value={argument}
            onChange={e => setArgument(e.target.value)}
            placeholder="Paste the argument text or describe the position you need to respond to…"
            rows={5}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        <div style={styles.row}>
          <div className="field">
            <label>Your Side</label>
            <SegmentedControl options={SIDE_OPTIONS} value={side} onChange={setSide}
              accentColor="var(--accent-violet)" disabled={isStreaming} />
          </div>
          <div className="field">
            <label>Response Type</label>
            <SegmentedControl options={RESPONSE_OPTIONS} value={responseType} onChange={setResponseType}
              accentColor="var(--accent-violet)" disabled={isStreaming} />
          </div>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button type="submit" className="btn-primary" disabled={isStreaming} style={styles.btn}>
          {isStreaming ? 'Generating Block…' : 'Generate Block'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-violet)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16 },
  textarea: { width: '100%', resize: 'vertical', minHeight: 120 },
  row: { display: 'flex', gap: 32, flexWrap: 'wrap' },
  btn: { alignSelf: 'flex-start', minWidth: 180 },
};
```

- [ ] **Step 2: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/BlockLibraryPanel.jsx
git commit -m "feat: BlockLibraryPanel — argument input, side/response-type controls"
```

---

### Task 10: ShellGeneratorPanel.jsx

**Files:**
- Create: `frontend/src/components/ShellGeneratorPanel.jsx`

- [ ] **Step 1: Create ShellGeneratorPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const SHELL_TYPE_OPTIONS = [
  { value: 'Theory', label: '⚖ Theory' },
  { value: 'Kritik', label: '◈ Kritik' },
];

const THEORY_EXAMPLES = [
  'Opponent ran a new affirmative case without disclosure',
  'Multiple conditional advocacies (conditionality bad)',
  'Spec — opponent\'s plan text is under-specific',
  'Disclosure theory — opponent didn\'t disclose round reports',
];

export default function ShellGeneratorPanel() {
  const [shellType, setShellType] = useState('Theory');
  const [violation, setViolation] = useState('');
  const [interp, setInterp] = useState('');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleGenerate(e) {
    e.preventDefault();
    if (!violation.trim()) { setError('Describe the violation or kritik thesis.'); return; }
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/shells',
        { shell_type: shellType, violation_or_thesis: violation.trim(), interp: interp.trim() },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="🛡"
        title="Shell Generator"
        subtitle="Generate complete theory shells and kritik shells — read-ready with interpretation, standards, voters, and 2AC prep."
        accentColor="var(--accent-amber)"
      />

      <form onSubmit={handleGenerate} style={styles.form}>
        <div className="field">
          <label>Shell Type</label>
          <SegmentedControl options={SHELL_TYPE_OPTIONS} value={shellType} onChange={setShellType}
            accentColor="var(--accent-amber)" disabled={isStreaming} />
        </div>

        <div className="field">
          <label>{shellType === 'Theory' ? 'Violation' : 'K Thesis / Link'}</label>
          <textarea
            value={violation}
            onChange={e => setViolation(e.target.value)}
            placeholder={shellType === 'Theory'
              ? 'Describe what the opponent did that violated norms, e.g. "ran a new aff without prior disclosure"'
              : 'State the K thesis and link, e.g. "opponent\'s case relies on capitalism as a given — run anti-cap K"'}
            rows={3}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        {shellType === 'Theory' && (
          <>
            <div className="field">
              <label>Suggested Interpretation (optional)</label>
              <input
                type="text"
                value={interp}
                onChange={e => setInterp(e.target.value)}
                placeholder='e.g. "Debaters must disclose their cases 24 hours before the round"'
                disabled={isStreaming}
              />
            </div>

            <div style={styles.examples}>
              <span style={styles.examplesLabel}>Quick examples:</span>
              {THEORY_EXAMPLES.map(ex => (
                <button key={ex} type="button" onClick={() => setViolation(ex)}
                  disabled={isStreaming} style={styles.exampleChip}>
                  {ex}
                </button>
              ))}
            </div>
          </>
        )}

        {error && <div className="error-text">{error}</div>}

        <button type="submit" className="btn-primary" disabled={isStreaming} style={{
          ...styles.btn,
          background: 'linear-gradient(135deg, var(--accent-amber), #d97706)',
        }}>
          {isStreaming ? 'Writing Shell…' : `Generate ${shellType} Shell`}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-amber)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16 },
  textarea: { width: '100%', resize: 'vertical', minHeight: 90 },
  examples: { display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  examplesLabel: { fontSize: 11, color: 'var(--text-muted)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em' },
  exampleChip: {
    background: 'var(--bg-elevated)', color: 'var(--text-secondary)',
    border: '1px solid var(--border)', borderRadius: 20,
    padding: '4px 12px', fontSize: 12, cursor: 'pointer',
    transition: 'border-color 0.15s, color 0.15s',
  },
  btn: { alignSelf: 'flex-start', minWidth: 200 },
};
```

- [ ] **Step 2: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/ShellGeneratorPanel.jsx
git commit -m "feat: ShellGeneratorPanel — theory/kritik toggle, violation input, quick examples"
```

---

### Task 11: PhilosophyCoachPanel.jsx

**Files:**
- Create: `frontend/src/components/PhilosophyCoachPanel.jsx`

- [ ] **Step 1: Create PhilosophyCoachPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';

const FRAMEWORKS = [
  'Kantian Ethics (Categorical Imperative)',
  'Utilitarianism (Mill)',
  'Rawlsian Contractualism (Veil of Ignorance)',
  'Virtue Ethics (Aristotle)',
  'Care Ethics (Noddings)',
  'Social Contract Theory (Hobbes/Locke/Rousseau)',
  'Libertarianism (Nozick)',
  'Communitarianism (Sandel)',
  'Existentialism (Sartre)',
  'Critical Theory (Frankfurt School)',
];

export default function PhilosophyCoachPanel() {
  const [framework, setFramework] = useState('');
  const [applyToTopic, setApplyToTopic] = useState(true);
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleGenerate(e) {
    e.preventDefault();
    if (!framework.trim()) { setError('Enter or select a framework.'); return; }
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/philosophy',
        { framework: framework.trim(), apply_to_topic: applyToTopic },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="🧠"
        title="Philosophy Coach"
        subtitle="Deep-dive any philosophical framework — from the primary texts to in-round application and common objections."
        accentColor="var(--accent-violet)"
      />

      <form onSubmit={handleGenerate} style={styles.form}>
        <div className="field">
          <label>Framework</label>
          <input
            type="text"
            value={framework}
            onChange={e => setFramework(e.target.value)}
            placeholder='e.g. "Kantian Ethics", "Utilitarianism", "Rawlsian Contractualism"'
            disabled={isStreaming}
            list="framework-suggestions"
          />
          <datalist id="framework-suggestions">
            {FRAMEWORKS.map(f => <option key={f} value={f} />)}
          </datalist>
        </div>

        <div style={styles.quickPicks}>
          <span style={styles.quickLabel}>Quick picks:</span>
          {['Kantian Ethics', 'Utilitarianism', 'Rawlsian Contractualism', 'Virtue Ethics'].map(f => (
            <button key={f} type="button" onClick={() => setFramework(f)}
              disabled={isStreaming} style={{
                ...styles.chip,
                ...(framework === f ? styles.chipActive : {}),
              }}>
              {f}
            </button>
          ))}
        </div>

        <div style={styles.toggleRow}>
          <label style={{ ...styles.toggleLabel, textTransform: 'none', fontSize: 13 }}>
            <input
              type="checkbox"
              checked={applyToTopic}
              onChange={e => setApplyToTopic(e.target.checked)}
              disabled={isStreaming}
              style={{ marginRight: 8, accentColor: 'var(--accent-violet)' }}
            />
            Apply to current resolution (requires topic set in sidebar)
          </label>
        </div>

        {error && <div className="error-text">{error}</div>}

        <button type="submit" className="btn-primary" disabled={isStreaming} style={styles.btn}>
          {isStreaming ? 'Coaching…' : 'Teach This Framework'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-violet)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16 },
  quickPicks: { display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  quickLabel: { fontSize: 11, color: 'var(--text-muted)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.07em' },
  chip: {
    background: 'var(--bg-elevated)', color: 'var(--text-secondary)',
    border: '1px solid var(--border)', borderRadius: 20,
    padding: '5px 14px', fontSize: 12, cursor: 'pointer',
    transition: 'all 0.15s',
  },
  chipActive: {
    background: 'rgba(124,111,255,0.15)',
    borderColor: 'var(--accent-violet)',
    color: 'var(--accent-violet)',
  },
  toggleRow: { display: 'flex', alignItems: 'center' },
  toggleLabel: { color: 'var(--text-secondary)', cursor: 'pointer', letterSpacing: 0 },
  btn: { alignSelf: 'flex-start', minWidth: 200 },
};
```

- [ ] **Step 2: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/PhilosophyCoachPanel.jsx
git commit -m "feat: PhilosophyCoachPanel — framework input, quick picks, topic-application toggle"
```

---

### Task 12: PostRoundDebriefPanel.jsx

**Files:**
- Create: `frontend/src/components/PostRoundDebriefPanel.jsx`

- [ ] **Step 1: Create PostRoundDebriefPanel.jsx**

```jsx
import React, { useState } from 'react';
import { streamPost } from '../hooks/useStream';
import StreamOutput from './StreamOutput';
import PageHeader from './PageHeader';
import SegmentedControl from './SegmentedControl';

const SIDE_OPTIONS = [{ value: 'Aff', label: 'Aff' }, { value: 'Neg', label: 'Neg' }];
const RESULT_OPTIONS = [
  { value: 'Win', label: 'Win' },
  { value: 'Loss', label: 'Loss' },
  { value: 'Unknown', label: '?' },
];

export default function PostRoundDebriefPanel() {
  const [notes, setNotes] = useState('');
  const [side, setSide] = useState('Aff');
  const [result, setResult] = useState('Loss');
  const [output, setOutput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState('');

  async function handleDebrief(e) {
    e.preventDefault();
    if (!notes.trim()) { setError('Paste your flow notes or describe what happened in the round.'); return; }
    setError(''); setOutput(''); setIsStreaming(true);
    try {
      await streamPost('/api/debrief',
        { notes: notes.trim(), side, result },
        chunk => setOutput(p => p + chunk),
        () => setIsStreaming(false),
      );
    } catch (err) { setError('Stream failed: ' + err.message); setIsStreaming(false); }
  }

  return (
    <div style={styles.page}>
      <PageHeader
        icon="📝"
        title="Post-Round Debrief"
        subtitle="Paste your flow notes or describe what happened — get a structured coaching debrief: drops, concessions, what to research next."
        accentColor="var(--accent-green)"
      />

      <form onSubmit={handleDebrief} style={styles.form}>
        <div style={styles.row}>
          <div className="field">
            <label>Your Side</label>
            <SegmentedControl options={SIDE_OPTIONS} value={side} onChange={setSide}
              accentColor="var(--accent-green)" disabled={isStreaming} />
          </div>
          <div className="field">
            <label>Result</label>
            <SegmentedControl options={RESULT_OPTIONS} value={result} onChange={setResult}
              accentColor="var(--accent-green)" disabled={isStreaming} />
          </div>
        </div>

        <div className="field">
          <label>Round Notes / Flow Description</label>
          <textarea
            value={notes}
            onChange={e => setNotes(e.target.value)}
            placeholder={`Paste your flow, speech notes, or describe the round. Example:\n\n"Ran Kant AC. Opponent ran util framework + 2 contentions — C1 on inequality, C2 on autonomy. I dropped C2 impact in 1AR. Lost on framework 2-1."`}
            rows={10}
            disabled={isStreaming}
            style={styles.textarea}
          />
        </div>

        {error && <div className="error-text">{error}</div>}

        <button type="submit" className="btn-primary" disabled={isStreaming} style={{
          ...styles.btn,
          background: 'linear-gradient(135deg, var(--accent-green), #059669)',
        }}>
          {isStreaming ? 'Analyzing Round…' : 'Get Debrief'}
        </button>
      </form>

      <StreamOutput content={output} isStreaming={isStreaming} accentColor="var(--accent-green)" />
    </div>
  );
}

const styles = {
  page: { padding: '36px 40px', maxWidth: 920 },
  form: { display: 'flex', flexDirection: 'column', gap: 16 },
  row: { display: 'flex', gap: 32, flexWrap: 'wrap' },
  textarea: { width: '100%', resize: 'vertical', minHeight: 180 },
  btn: { alignSelf: 'flex-start', minWidth: 180 },
};
```

- [ ] **Step 2: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/components/PostRoundDebriefPanel.jsx
git commit -m "feat: PostRoundDebriefPanel — side/result controls, notes textarea, green accent"
```

---

### Task 13: Wire Routes + Sidebar Nav

**Files:**
- Modify: `frontend/src/App.jsx`
- Modify: `frontend/src/components/Sidebar.jsx`

- [ ] **Step 1: Update App.jsx to add 5 new routes**

In `frontend/src/App.jsx`, add imports and routes:

```jsx
import TopicAnalysisPanel from './components/TopicAnalysisPanel';
import BlockLibraryPanel from './components/BlockLibraryPanel';
import ShellGeneratorPanel from './components/ShellGeneratorPanel';
import PhilosophyCoachPanel from './components/PhilosophyCoachPanel';
import PostRoundDebriefPanel from './components/PostRoundDebriefPanel';
```

Add inside `<Routes>` after the existing drill route:

```jsx
<Route path="/topic-analysis" element={<TopicAnalysisPanel />} />
<Route path="/blocks"         element={<BlockLibraryPanel />} />
<Route path="/shells"         element={<ShellGeneratorPanel />} />
<Route path="/philosophy"     element={<PhilosophyCoachPanel />} />
<Route path="/debrief"        element={<PostRoundDebriefPanel />} />
```

- [ ] **Step 2: Update NAV_LINKS in Sidebar.jsx**

Find the `NAV_LINKS` array and add 5 entries after the existing 5:

```jsx
const NAV_LINKS = [
  { to: '/scout',          label: 'Scout',         icon: '⬡', accent: 'var(--accent-cyan)' },
  { to: '/build-case',     label: 'Case Builder',  icon: '◈', accent: 'var(--accent-violet)' },
  { to: '/strategy',       label: 'Strategy',      icon: '◎', accent: 'var(--accent-amber)' },
  { to: '/judge',          label: 'Judge',         icon: '◉', accent: 'var(--accent-gold)' },
  { to: '/drill',          label: 'Drill Coach',   icon: '◆', accent: 'var(--accent-red)' },
  // ── New substance panels ──────────────────────────────────────────────────
  { to: '/topic-analysis', label: 'Topic',         icon: '◐', accent: 'var(--accent-teal)' },
  { to: '/blocks',         label: 'Blocks',        icon: '▣', accent: 'var(--accent-violet)' },
  { to: '/shells',         label: 'Shells',        icon: '◬', accent: 'var(--accent-amber)' },
  { to: '/philosophy',     label: 'Philosophy',    icon: '◍', accent: 'var(--accent-violet)' },
  { to: '/debrief',        label: 'Debrief',       icon: '◫', accent: 'var(--accent-green)' },
];
```

Add a visual divider between the two groups by splitting the nav render — insert a thin `<div style={{ height:1, background:'var(--border-subtle)', margin:'6px 12px' }} />` between index 4 and 5 in the mapped nav.

- [ ] **Step 3: Verify all 10 routes resolve in browser**

```bash
cd frontend && npm run dev
# Visit each: /topic-analysis, /blocks, /shells, /philosophy, /debrief
# Confirm PageHeader renders, buttons are clickable
```

- [ ] **Step 4: Commit**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
git add frontend/src/App.jsx frontend/src/components/Sidebar.jsx
git commit -m "feat: wire 5 new routes + sidebar nav with section divider"
```

---

### Task 14: End-to-End Verification + Full Test Run

**Files:** No changes

- [ ] **Step 1: Start both servers**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
.venv/bin/uvicorn api.main:app --reload --port 8000 &
cd frontend && npm run dev &
```

- [ ] **Step 2: Smoke test each new endpoint with curl**

```bash
# Set a topic first
curl -s -X POST http://localhost:8000/api/topic \
  -H "Content-Type: application/json" \
  -d '{"resolution": "Resolved: Civil disobedience in a democracy is justified."}' | python3 -c "import sys,json; print(json.load(sys.stdin))"

# Test blocks endpoint (non-streaming check)
curl -s -X POST http://localhost:8000/api/blocks \
  -H "Content-Type: application/json" \
  -d '{"argument": "util framework — maximize aggregate welfare", "side": "Neg", "response_type": "Deny"}' \
  --max-time 5 -o /dev/null -w "%{http_code}"
```
Expected: `{"ok": True}` for topic, `200` for blocks

- [ ] **Step 3: Run all tests**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep
pytest --tb=short
```
Expected: 136 + 10 = 146 passed

- [ ] **Step 4: Final commit**

```bash
git add -A
git commit -m "feat: substance overhaul complete — 5 new agents, 7 endpoints, 5 panels, 146 tests passing"
```

---

### Task 15: Wire Feature Buttons into Existing Panels + Difficulty Passthrough

**Files:**
- Modify: `frontend/src/components/ScoutPanel.jsx` — add "Neg Blocks" tab + button
- Modify: `frontend/src/components/CaseBuilderPanel.jsx` — add "Block File" button
- Modify: `frontend/src/components/DrillPanel.jsx` — pass difficulty to API, add post-drill debrief button
- Modify: `api/main.py` — pass difficulty from DrillStartRequest to agent

- [ ] **Step 1: Update /api/drill/start handler to pass difficulty**

In `api/main.py`, find the existing `@app.post("/api/drill/start")` handler. Update it to read `difficulty` from the request and pass it to the agent:

```python
@app.post("/api/drill/start")
def start_drill(req: DrillStartRequest):
    agent = get_drill_agent()

    def run():
        yield from agent.start_drill(
            drill_type=req.type,
            side=req.side,
            difficulty=getattr(req, "difficulty", "standard"),
        )

    return make_streaming_response(run)
```

(`DrillStartRequest` now has `difficulty: str = "standard"` per Task 7 Step 3 — `getattr` used defensively in case the field was added after the class was defined.)

- [ ] **Step 2: Add "Neg Blocks" tab to ScoutPanel.jsx**

In `frontend/src/components/ScoutPanel.jsx`, update `TABS` and add the neg blocks stream state:

Change `const TABS = ['Report', 'Weaknesses'];` to:
```jsx
const TABS = ['Report', 'Weaknesses', 'Neg Blocks'];
```

Add state variables after `povError`:
```jsx
const [blocksOutput, setBlocksOutput] = useState('');
const [isBlocksStreaming, setIsBlocksStreaming] = useState(false);
const [blocksError, setBlocksError] = useState('');
```

Add handler after `handleScoutPov`:
```jsx
async function handleNegBlocks() {
  setBlocksError(''); setBlocksOutput(''); setIsBlocksStreaming(true); setActiveTab('Neg Blocks');
  try {
    await streamPost('/api/scout/blocks', { name: name.trim(), school: school.trim() },
      chunk => setBlocksOutput(p => p + chunk),
      () => setIsBlocksStreaming(false),
    );
  } catch (err) { setBlocksError('Stream failed: ' + err.message); setIsBlocksStreaming(false); }
}
```

Update `anyStreaming`:
```jsx
const anyStreaming = isStreaming || isPovStreaming || isBlocksStreaming;
```

Add "Neg Blocks" button after the "Scout Weaknesses" button in `btnRow`:
```jsx
{scoutDone && (
  <button type="button" className="btn-secondary" onClick={handleNegBlocks}
    disabled={anyStreaming} style={styles.btn}>
    {isBlocksStreaming ? 'Generating…' : (blocksOutput ? 'Re-generate Neg Blocks' : 'Generate Neg Blocks')}
  </button>
)}
```

Add the tab panel content inside the tabs section (after the Weaknesses panel):
```jsx
{activeTab === 'Neg Blocks' && (
  <>
    {blocksError && <div className="error-text" style={{ marginTop: 12 }}>{blocksError}</div>}
    <StreamOutput content={blocksOutput} isStreaming={isBlocksStreaming} accentColor="var(--accent-cyan)" />
  </>
)}
```

Update the tab `hasContent` check for the Neg Blocks tab:
```jsx
const hasContent = tab === 'Report' ? !!output : tab === 'Weaknesses' ? !!povOutput : !!blocksOutput;
```

- [ ] **Step 3: Add "Generate Block File" button to CaseBuilderPanel.jsx**

In `frontend/src/components/CaseBuilderPanel.jsx`, add state after `isStreaming`:
```jsx
const [blockFileOutput, setBlockFileOutput] = useState('');
const [isBlockFileStreaming, setIsBlockFileStreaming] = useState(false);
const [caseDone, setCaseDone] = useState(false);
```

Update `handleBuild` to set `caseDone` on completion:
```jsx
() => { setIsStreaming(false); setCaseDone(true); },
```

Reset `caseDone` at start of `handleBuild` (after `setOutput('')`):
```jsx
setCaseDone(false);
```

Add handler after `handleBuild`:
```jsx
async function handleBlockFile() {
  setIsBlockFileStreaming(true); setBlockFileOutput('');
  try {
    await streamPost('/api/case/blocks', { side, style, judge_type: judgeType || null },
      chunk => setBlockFileOutput(p => p + chunk),
      () => setIsBlockFileStreaming(false),
    );
  } catch (err) { setIsBlockFileStreaming(false); }
}
```

Add button after the Build Case button (only shown once case is built):
```jsx
{caseDone && (
  <button type="button" className="btn-secondary"
    onClick={handleBlockFile}
    disabled={isStreaming || isBlockFileStreaming}
    style={styles.btn}>
    {isBlockFileStreaming ? 'Generating Block File…' : (blockFileOutput ? 'Re-generate Block File' : 'Generate Block File')}
  </button>
)}
```

Add second `StreamOutput` below the first (for block file):
```jsx
{(blockFileOutput || isBlockFileStreaming) && (
  <div style={{ marginTop: 8 }}>
    <div style={styles.blockFileLabel}>Pre-emptive Block File</div>
    <StreamOutput content={blockFileOutput} isStreaming={isBlockFileStreaming} accentColor="var(--accent-violet)" />
  </div>
)}
```

Add to styles:
```jsx
blockFileLabel: {
  fontSize: 11, fontWeight: 700, color: 'var(--text-muted)',
  textTransform: 'uppercase', letterSpacing: '0.09em', marginTop: 24, marginBottom: 4,
},
```

- [ ] **Step 4: Add post-drill debrief button to DrillPanel.jsx**

In `frontend/src/components/DrillPanel.jsx`, add state after `elapsed`:
```jsx
const [debriefOutput, setDebriefOutput] = useState('');
const [isDebriefStreaming, setIsDebriefStreaming] = useState(false);
```

Add handler (uses `/api/debrief` with the full conversation as notes):
```jsx
async function handlePostDrillDebrief() {
  setDebriefOutput(''); setIsDebriefStreaming(true);
  const notes = messages
    .map(m => `${m.role === 'coach' ? 'COACH' : 'YOU'}: ${m.content}`)
    .join('\n\n');
  try {
    await streamPost('/api/debrief',
      { notes, side, result: 'Unknown' },
      chunk => setDebriefOutput(p => p + chunk),
      () => setIsDebriefStreaming(false),
    );
  } catch { setIsDebriefStreaming(false); }
}
```

In `handleReset`, also clear debrief state:
```jsx
setDebriefOutput(''); setIsDebriefStreaming(false);
```

After the chat wrapper closing tag, add the debrief section:
```jsx
{drillStarted && messages.length > 2 && !isStreaming && (
  <div style={{ marginTop: 16 }}>
    <button type="button" className="btn-secondary" onClick={handlePostDrillDebrief}
      disabled={isDebriefStreaming} style={{ minWidth: 200 }}>
      {isDebriefStreaming ? 'Analyzing Drill…' : 'Get Post-Drill Debrief'}
    </button>
    {(debriefOutput || isDebriefStreaming) && (
      <StreamOutput content={debriefOutput} isStreaming={isDebriefStreaming} accentColor="var(--accent-red)" />
    )}
  </div>
)}
```

- [ ] **Step 5: Verify all three panels work end-to-end**

```bash
cd frontend && npm run dev
# 1. Scout an opponent → confirm 3 tabs appear (Report / Weaknesses / Neg Blocks)
# 2. Build a case → confirm "Generate Block File" button appears after build completes
# 3. Complete a drill (3+ exchanges) → confirm "Get Post-Drill Debrief" button appears
```

- [ ] **Step 6: Run full test suite**

```bash
cd /Users/sanjaybollini/Desktop/Debate_LD_Prep && pytest --tb=short
```
Expected: 146 passed

- [ ] **Step 7: Final commit**

```bash
git add frontend/src/components/ScoutPanel.jsx \
        frontend/src/components/CaseBuilderPanel.jsx \
        frontend/src/components/DrillPanel.jsx \
        api/main.py
git commit -m "feat: wire neg-blocks tab, block-file button, post-drill debrief + difficulty passthrough"
```
