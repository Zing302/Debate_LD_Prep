from agents.debrief_agent import DebriefAgent

def test_debrief_agent_instantiates():
    agent = DebriefAgent(provider="anthropic", model="claude-sonnet-4-6")
    assert agent.name == "Debrief"
    assert "debrief" in agent._system_prompt.lower()
