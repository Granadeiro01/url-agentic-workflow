"""
src/graph_two_agents.py – Phase 2: Writer → Critic with revision loop.

Graph shape:
    START → writer → critic → (APPROVE → END | REVISE → writer)

The Critic enforces quality; the revision cap ensures the graph always terminates.

Architecture note (recyclable for swarms):
  Each agent node receives a clean "inbox" — a single HumanMessage with the
  context it needs — rather than raw shared state. This avoids the problem
  where LLMs misinterpret AIMessages from other agents as their own prior
  responses and return empty content. The shared state (user_request, draft,
  feedback, revision_count) is explicit and typed; each node reads what it
  needs and writes what it produces.
"""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

from src.prompts import WRITER_PROMPT, CRITIC_PROMPT


MAX_REVISIONS = 2


# ---------------------------------------------------------------------------
# State – explicit fields, not a shared message list
# ---------------------------------------------------------------------------

class WriterCriticState(TypedDict):
    user_request: str
    draft: str
    feedback: str
    revision_count: int


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_writer_critic_graph(llm: BaseChatModel):
    """
    Build the Writer → Critic graph with a revision loop.

    Args:
        llm: Chat model (provider-agnostic).

    Returns:
        A compiled LangGraph.
    """

    def writer_node(state: WriterCriticState) -> dict:
        """Writer: produce or revise a draft based on the request and any feedback."""
        prompt_parts = [f"User request: {state['user_request']}"]
        if state.get("feedback"):
            prompt_parts.append(f"Previous draft:\n{state['draft']}")
            prompt_parts.append(f"Critic feedback:\n{state['feedback']}")
            prompt_parts.append("Rewrite the draft addressing the feedback above.")
        messages = [
            SystemMessage(content=WRITER_PROMPT),
            HumanMessage(content="\n\n".join(prompt_parts)),
        ]
        response = llm.invoke(messages)
        return {"draft": response.content}

    def critic_node(state: WriterCriticState) -> dict:
        """Critic: review the draft and return APPROVE or REVISE: <feedback>."""
        messages = [
            SystemMessage(content=CRITIC_PROMPT),
            HumanMessage(content=(
                f"User request: {state['user_request']}\n\n"
                f"Writer draft:\n{state['draft']}"
            )),
        ]
        response = llm.invoke(messages)
        verdict = (response.content or "").strip()

        if verdict.upper().startswith("REVISE"):
            return {
                "feedback": verdict,
                "revision_count": state.get("revision_count", 0) + 1,
            }
        return {"feedback": verdict}

    def route_after_critic(state: WriterCriticState) -> str:
        feedback = (state.get("feedback") or "").strip().upper()
        if feedback.startswith("APPROVE"):
            return END
        if state.get("revision_count", 0) >= MAX_REVISIONS:
            return END
        return "writer"

    graph = StateGraph(WriterCriticState)
    graph.add_node("writer", writer_node)
    graph.add_node("critic", critic_node)

    graph.set_entry_point("writer")
    graph.add_edge("writer", "critic")
    graph.add_conditional_edges("critic", route_after_critic, {"writer": "writer", END: END})

    return graph.compile()


# ---------------------------------------------------------------------------
# Run helper
# ---------------------------------------------------------------------------

def run_writer_critic(graph, user_message: str) -> str:
    """
    Run the Writer–Critic graph and return the final draft.
    """
    initial_state: WriterCriticState = {
        "user_request": user_message,
        "draft": "",
        "feedback": "",
        "revision_count": 0,
    }
    final_state = graph.invoke(initial_state)
    return final_state.get("draft") or "(No draft produced.)"
