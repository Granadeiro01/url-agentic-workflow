"""
src/agents.py – Reusable agent node factory.

Any graph (Phase 1, 2, 3, or future swarms) can create an agent node
by calling make_agent_node(). This avoids duplicating LLM-call boilerplate
across graph files.

Usage:
    writer_node = make_agent_node(llm, name="writer", system_prompt=WRITER_PROMPT)
    graph.add_node("writer", writer_node)
"""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import SystemMessage


def make_agent_node(
    llm: BaseChatModel,
    system_prompt: str,
    name: str = "agent",
):
    """
    Create a LangGraph node function that calls the LLM with a system prompt.

    Args:
        llm:           Chat model (provider-agnostic, from get_llm()).
        system_prompt: Instructions for this agent's role.
        name:          Human-readable name (for logging/debugging).

    Returns:
        A function(state) -> dict suitable for graph.add_node().
    """
    def node(state: dict) -> dict:
        messages = state["messages"]
        response = llm.invoke([SystemMessage(content=system_prompt)] + messages)
        return {"messages": [response]}

    node.__name__ = f"{name}_node"
    return node
