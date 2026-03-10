"""
config/llm.py

LLM factory: build the chat model from env (LLM_PROVIDER + keys / local URL).
The graph only receives this model and stays provider-agnostic.
"""

import os

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

from config.env import get_api_key


def get_llm_provider() -> str:
    """Return LLM_PROVIDER from env. Default: anthropic."""
    return os.environ.get("LLM_PROVIDER", "anthropic").strip().lower()


def get_llm() -> BaseChatModel:
    """
    Build the chat model from env.

    Uses LLM_PROVIDER:
      - anthropic  → ChatAnthropic (ANTHROPIC_API_KEY)
      - openai     → ChatOpenAI (OPENAI_API_KEY)
      - groq       → ChatGroq (GROQ_API_KEY)
      - google     → ChatGoogleGenerativeAI (GEMINI_API_KEY; same env var as Google’s docs)
      - local      → ChatOpenAI with base_url for Ollama (no API key)

    Returns:
        A LangChain chat model with .invoke() and .bind_tools().
    """
    provider = get_llm_provider()

    if provider == "anthropic":
        return ChatAnthropic(
            model=os.environ.get("ANTHROPIC_MODEL", "claude-3-5-haiku-20241022"),
            api_key=get_api_key("anthropic"),
            temperature=0,
        )
    if provider == "openai":
        return ChatOpenAI(
            model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            api_key=get_api_key("openai"),
            temperature=0,
        )
    if provider == "groq":
        return ChatGroq(
            model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
            api_key=get_api_key("groq"),
            temperature=0,
        )
    if provider == "google":
        return ChatGoogleGenerativeAI(
            model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"),
            google_api_key=get_api_key("google"),
            temperature=0,
        )
    if provider == "local":
        base_url = os.environ.get("LOCAL_MODEL_URL", "http://localhost:11434/v1")
        model_name = os.environ.get("LOCAL_MODEL_NAME", "llama3.2")
        return ChatOpenAI(
            model=model_name,
            base_url=base_url,
            api_key="ollama",  # Ollama doesn't check; some clients require non-empty
            temperature=0,
        )

    raise ValueError(
        f"Unknown LLM_PROVIDER '{provider}'. Use: anthropic, openai, groq, google, or local."
    )
