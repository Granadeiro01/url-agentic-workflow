"""
src/graph.py  –  Phase 1: single agent + tools

Graph shape:   START → agent → (tool call loop) → END

How it works:
  1. The user message enters as the initial state (a list of messages).
  2. The agent node calls the LLM. If the LLM wants to call a tool,
     LangGraph routes to the built-in ToolNode automatically.
  3. The ToolNode executes the tool and appends the result to state.
  4. Control returns to the agent, which produces a final answer.
  5. When the agent returns a plain message (no tool call), the graph ends.
"""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, BaseMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from typing import Annotated
from typing_extensions import TypedDict


# ---------------------------------------------------------------------------
# State definition
# ---------------------------------------------------------------------------

MAX_TOOL_ROUNDS = 5  # safety net: stop after this many agent→tool loops

class AgentState(TypedDict):
    # add_messages is a LangGraph reducer: new messages are appended,
    # not replaced. This keeps the full conversation history in state.
    messages: Annotated[list[BaseMessage], add_messages]


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_graph(llm: BaseChatModel, tools: list[BaseTool]) -> StateGraph:
    """
    Build and compile the Phase 1 agent graph.

    Args:
        llm:   Chat model from get_llm() (provider-agnostic).
        tools: List of tools the agent may call (from get_tools()).

    Returns:
        A compiled LangGraph ready to invoke.
    """
    model = llm.bind_tools(tools)

    tool_node = ToolNode(tools)

    # --- nodes ---

    def agent_node(state: AgentState) -> dict:
        """Call the LLM with the current message history."""
        response = model.invoke(state["messages"])
        return {"messages": [response]}

    def should_continue(state: AgentState) -> str:
        """Route: if the last message has tool calls, go to tools; else end.
        Stops after MAX_TOOL_ROUNDS to prevent infinite loops from weaker models."""
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            tool_rounds = sum(
                1 for m in state["messages"]
                if hasattr(m, "tool_calls") and m.tool_calls
            )
            if tool_rounds >= MAX_TOOL_ROUNDS:
                return END
            return "tools"
        return END

    # --- graph wiring ---

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")   # after a tool runs, go back to the agent

    return graph.compile()


# ---------------------------------------------------------------------------
# Run helper
# ---------------------------------------------------------------------------

def run(graph, user_message: str) -> str:
    """
    Send a user message through the graph and return the final text response.

    Args:
        graph:        A compiled graph returned by build_graph().
        user_message: Plain text from the user.

    Returns:
        The agent's final response as a string.
    """
    initial_state = {"messages": [HumanMessage(content=user_message)]}
    final_state = graph.invoke(initial_state)
    messages = final_state["messages"]

    # Last message might be a ToolMessage or AIMessage with empty content.
    # Use the last AIMessage that has non-empty content, else last message's content.
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            return msg.content if isinstance(msg.content, str) else str(msg.content)
    last = messages[-1]
    content = getattr(last, "content", None)
    if content is not None and content != "":
        return content if isinstance(content, str) else str(content)
    return "(No text response from the agent.)"
