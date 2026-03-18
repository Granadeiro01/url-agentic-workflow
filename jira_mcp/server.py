"""
Jira MCP server: tools to read, create, update, delete, and search Jira issues (tickets).

Uses ATLASSIAN_SITE_NAME, ATLASSIAN_USER_EMAIL, and ATLASSIAN_API_TOKEN from config.
"""

import json
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from jira_mcp import api as jira_api
from jira_mcp.config import get_jira_config

mcp = FastMCP("jira_mcp", json_response=True)


def _cfg() -> tuple[str, str, str]:
    base_url, email, token = get_jira_config()
    return (base_url, jira_api._auth(email, token))


def _handle_error(e: Exception) -> str:
    if isinstance(e, httpx.HTTPStatusError):
        try:
            body = e.response.json()
            msg = body.get("errorMessages", body.get("errors", str(body)))
        except Exception:
            msg = e.response.text or str(e)
        if e.response.status_code == 404:
            return f"Error: Issue or resource not found. Check the key or ID. Details: {msg}"
        if e.response.status_code == 400:
            return f"Error: Bad request (e.g. invalid project key or field). Details: {msg}"
        if e.response.status_code == 401:
            return "Error: Invalid credentials. Check ATLASSIAN_USER_EMAIL and ATLASSIAN_API_TOKEN."
        if e.response.status_code == 403:
            return "Error: Permission denied. Your account may not have access to this project or action."
        return f"Error: Jira API returned {e.response.status_code}. Details: {msg}"
    if isinstance(e, httpx.TimeoutException):
        return "Error: Request timed out. Try again."
    return f"Error: {type(e).__name__}: {e}"


# --- Input models ---


class GetIssueInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    issue_id_or_key: str = Field(
        ...,
        description="Issue key (e.g. PROJ-123) or numeric ID",
        min_length=1,
        max_length=64,
    )


class CreateIssueInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    project_key: str = Field(
        ...,
        description="Project key (e.g. PROJ, RESEARCH)",
        min_length=1,
        max_length=16,
    )
    summary: str = Field(
        ...,
        description="Issue title/summary",
        min_length=1,
        max_length=500,
    )
    issue_type: str = Field(
        default="Task",
        description="Issue type name (e.g. Task, Bug, Story)",
        max_length=64,
    )
    description: str | None = Field(
        default=None,
        description="Optional issue description (plain text)",
        max_length=32000,
    )


class UpdateIssueInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    issue_id_or_key: str = Field(
        ...,
        description="Issue key or ID to update",
        min_length=1,
        max_length=64,
    )
    summary: str | None = Field(default=None, description="New summary/title", max_length=500)
    description: str | None = Field(
        default=None,
        description="New description (plain text); omit to leave unchanged",
        max_length=32000,
    )


class DeleteIssueInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    issue_id_or_key: str = Field(
        ...,
        description="Issue key or ID to delete (e.g. PROJ-123)",
        min_length=1,
        max_length=64,
    )


class SearchIssuesInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    jql: str = Field(
        ...,
        description="JQL query (e.g. project = PROJ, assignee = currentUser(), status != Done)",
        min_length=1,
        max_length=2000,
    )
    max_results: int = Field(
        default=20,
        description="Maximum number of issues to return",
        ge=1,
        le=100,
    )
    next_page_token: str | None = Field(
        default=None,
        description="Token for next page (from previous search response)",
    )


# --- Tools ---


@mcp.tool(
    name="jira_get_issue",
    annotations={
        "title": "Get Jira issue",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def jira_get_issue(params: GetIssueInput) -> str:
    """Get a single Jira issue by key or ID. Returns full issue details including fields and metadata."""
    try:
        base_url, auth = _cfg()
        data = await jira_api.get_issue(base_url, auth, params.issue_id_or_key)
        return json.dumps(data, indent=2)
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="jira_create_issue",
    annotations={
        "title": "Create Jira issue",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def jira_create_issue(params: CreateIssueInput) -> str:
    """Create a new Jira issue (ticket) in the given project. Returns the new issue key and id."""
    try:
        base_url, auth = _cfg()
        data = await jira_api.create_issue(
            base_url,
            auth,
            project_key=params.project_key,
            summary=params.summary,
            issue_type_name=params.issue_type,
            description=params.description,
        )
        return json.dumps(data, indent=2)
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="jira_update_issue",
    annotations={
        "title": "Update Jira issue",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def jira_update_issue(params: UpdateIssueInput) -> str:
    """Update an existing Jira issue. Provide at least one of summary or description to change."""
    try:
        base_url, auth = _cfg()
        fields: dict[str, Any] = {}
        if params.summary is not None:
            fields["summary"] = params.summary
        if params.description is not None:
            fields["description"] = params.description
        if not fields:
            return "Error: Provide at least one of summary or description to update."
        await jira_api.update_issue(
            base_url, auth, params.issue_id_or_key, fields
        )
        return json.dumps(
            {"ok": True, "message": f"Issue {params.issue_id_or_key} updated."},
            indent=2,
        )
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="jira_delete_issue",
    annotations={
        "title": "Delete Jira issue",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
async def jira_delete_issue(params: DeleteIssueInput) -> str:
    """Permanently delete a Jira issue. This cannot be undone."""
    try:
        base_url, auth = _cfg()
        await jira_api.delete_issue(base_url, auth, params.issue_id_or_key)
        return json.dumps(
            {"ok": True, "message": f"Issue {params.issue_id_or_key} deleted."},
            indent=2,
        )
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="jira_search_issues",
    annotations={
        "title": "Search Jira issues",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True,
    },
)
async def jira_search_issues(params: SearchIssuesInput) -> str:
    """Search Jira issues using JQL. Returns a list of matching issues with pagination (nextPageToken)."""
    try:
        base_url, auth = _cfg()
        data = await jira_api.search_issues(
            base_url,
            auth,
            jql=params.jql,
            max_results=params.max_results,
            next_page_token=params.next_page_token,
        )
        return json.dumps(data, indent=2)
    except Exception as e:
        return _handle_error(e)
