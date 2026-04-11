from agents.block_agent import BlockAgent

def test_block_agent_instantiates():
    agent = BlockAgent(provider="anthropic", model="claude-sonnet-4-6")
    assert agent.name == "Block"
    assert "block" in agent._system_prompt.lower()
