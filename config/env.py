"""
config/env.py

Single place for loading environment variables.
Call load_env() once at startup (e.g. in run_url_workflow.py).
Use get_api_key(provider) to retrieve any key by name.
Use require_keys(providers) to validate required keys early.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Map of short provider names → env variable names.
# Add new providers here as you integrate them.
_KEY_MAP: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "groq": "GROQ_API_KEY",
    "google": "GEMINI_API_KEY",  # Google docs use GEMINI_API_KEY; we match that
    "tavily": "TAVILY_API_KEY",
    # Future MCP integrations:
    # "jira": "MCP_JIRA_TOKEN",
    # "obsidian": "MCP_OBSIDIAN_VAULT_PATH",
}


def load_env() -> None:
    """Load variables from the .env file into the process environment."""
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)


def get_api_key(provider: str) -> str:
    """
    Return the API key for the given provider.

    Args:
        provider: Short name, e.g. "openai" or "anthropic".

    Returns:
        The value of the corresponding environment variable.

    Raises:
        KeyError: If the provider name is not in _KEY_MAP.
        ValueError: If the variable is set but empty.
        RuntimeError: If the variable is not set at all.
    """
    if provider not in _KEY_MAP:
        known = ", ".join(_KEY_MAP.keys())
        raise KeyError(f"Unknown provider '{provider}'. Known providers: {known}")

    var_name = _KEY_MAP[provider]
    value = os.environ.get(var_name)

    if value is None:
        raise RuntimeError(
            f"Environment variable '{var_name}' is not set. "
            f"Copy .env.example to .env and add your {provider} key."
        )
    if not value.strip():
        raise ValueError(
            f"Environment variable '{var_name}' is empty. "
            f"Open .env and add a real key for {provider}."
        )

    return value


def require_keys(providers: list[str]) -> None:
    """
    Validate that all listed providers have their keys set.
    Exits early with a clear error message if any key is missing.

    Call this once at startup so problems surface immediately.
    """
    errors: list[str] = []
    for provider in providers:
        try:
            get_api_key(provider)
        except (KeyError, ValueError, RuntimeError) as exc:
            errors.append(str(exc))

    if errors:
        print("\n[Config error] Missing or invalid API keys:\n")
        for err in errors:
            print(f"  • {err}")
        print()
        sys.exit(1)
