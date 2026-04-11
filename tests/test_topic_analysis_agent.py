from agents.topic_analysis_agent import TopicAnalysisAgent


def test_topic_analysis_agent_instantiates():
    agent = TopicAnalysisAgent(provider="anthropic", model="claude-sonnet-4-6")
    assert agent.name == "Topic Analysis"
    assert "resolution" in agent._system_prompt.lower()
