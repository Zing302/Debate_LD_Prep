from agents.philosophy_agent import PhilosophyAgent

def test_philosophy_agent_instantiates():
    agent = PhilosophyAgent(provider="anthropic", model="claude-sonnet-4-6")
    assert agent.name == "Philosophy"
    assert "framework" in agent._system_prompt.lower()
