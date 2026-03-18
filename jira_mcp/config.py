"""
Jira MCP server config.

Requires in .env (or MCP server env):
- ATLASSIAN_SITE_NAME: your Atlassian site name (e.g. researchprojects → researchprojects.atlassian.net)
- ATLASSIAN_USER_EMAIL: email used for Atlassian account
- ATLASSIAN_API_TOKEN: API token from https://id.atlassian.com/manage-profile/security/api-tokens
"""

import os


def get_jira_config() -> tuple[str, str, str]:
    """
    Returns (base_url, email, api_token) for Jira Cloud REST API.
    base_url is https://{site}.atlassian.net (no trailing slash).
    """
    site = os.environ.get("ATLASSIAN_SITE_NAME", "").strip().lower()
    email = os.environ.get("ATLASSIAN_USER_EMAIL", "").strip()
    token = os.environ.get("ATLASSIAN_API_TOKEN", "").strip().strip('"')
    if not site:
        raise RuntimeError(
            "ATLASSIAN_SITE_NAME is not set. Set it in .env to your Jira site name (e.g. researchprojects)."
        )
    if not email:
        raise RuntimeError(
            "ATLASSIAN_USER_EMAIL is not set. Set it in .env to your Atlassian account email."
        )
    if not token:
        raise RuntimeError(
            "ATLASSIAN_API_TOKEN is not set. Create one at https://id.atlassian.com/manage-profile/security/api-tokens"
        )
    base = f"https://{site}.atlassian.net"
    return (base, email, token)
