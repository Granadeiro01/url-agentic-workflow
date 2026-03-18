"""
Jira Cloud REST API v3 client (issues: read, create, update, delete, search).

Uses Basic auth with ATLASSIAN_USER_EMAIL and ATLASSIAN_API_TOKEN.
"""

import base64
import json
from typing import Any

import httpx

# Atlassian Document Format: wrap plain text as a single paragraph for description
def _text_to_adf(text: str) -> dict:
    """Convert plain text to Jira v3 description format (ADF)."""
    if not text or not text.strip():
        return {"type": "doc", "version": 1, "content": []}
    return {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "paragraph",
                "content": [{"type": "text", "text": text.strip()}],
            }
        ],
    }


async def _request(
    base_url: str,
    auth_header: str,
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> Any:
    """Send request to Jira REST API v3. path should start with /rest/api/3/..."""
    url = f"{base_url.rstrip('/')}{path}"
    headers = {
        "Accept": "application/json",
        "Authorization": auth_header,
    }
    if json_body is not None:
        headers["Content-Type"] = "application/json"
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method,
            url,
            headers=headers,
            params=params,
            json=json_body,
        )
        if response.status_code in (204, 201) and not response.content:
            return None
        if response.status_code in (200, 201):
            return response.json() if response.content else None
        try:
            err = response.json()
            msg = err.get("errorMessages", err.get("errors", str(err)))
        except Exception:
            msg = response.text or f"HTTP {response.status_code}"
        raise httpx.HTTPStatusError(
            f"Jira API error: {msg}",
            request=response.request,
            response=response,
        )


def _auth(email: str, api_token: str) -> str:
    """Basic auth header value for Jira Cloud."""
    raw = f"{email}:{api_token}"
    encoded = base64.b64encode(raw.encode()).decode()
    return f"Basic {encoded}"


# --- Issue CRUD ---


async def get_issue(base_url: str, auth: str, issue_id_or_key: str) -> dict:
    """GET /rest/api/3/issue/{issueIdOrKey}. Returns issue details."""
    path = f"/rest/api/3/issue/{issue_id_or_key.strip()}"
    return await _request(base_url, auth, "GET", path)


async def create_issue(
    base_url: str,
    auth: str,
    project_key: str,
    summary: str,
    issue_type_name: str = "Task",
    description: str | None = None,
) -> dict:
    """POST /rest/api/3/issue. Creates an issue. Returns created issue key and id."""
    body = {
        "fields": {
            "project": {"key": project_key.strip()},
            "issuetype": {"name": issue_type_name.strip()},
            "summary": summary.strip(),
        }
    }
    if description is not None and description.strip():
        body["fields"]["description"] = _text_to_adf(description)
    return await _request(base_url, auth, "POST", "/rest/api/3/issue", json_body=body)


async def update_issue(
    base_url: str,
    auth: str,
    issue_id_or_key: str,
    fields: dict[str, Any],
) -> None:
    """PUT /rest/api/3/issue/{issueIdOrKey}. Update issue fields (e.g. summary, description)."""
    key = issue_id_or_key.strip()
    # If caller passed description as string, convert to ADF
    if "description" in fields and isinstance(fields["description"], str):
        fields = {**fields, "description": _text_to_adf(fields["description"])}
    payload = {"fields": fields}
    await _request(base_url, auth, "PUT", f"/rest/api/3/issue/{key}", json_body=payload)


async def delete_issue(base_url: str, auth: str, issue_id_or_key: str) -> None:
    """DELETE /rest/api/3/issue/{issueIdOrKey}. Permanently delete an issue."""
    path = f"/rest/api/3/issue/{issue_id_or_key.strip()}"
    await _request(base_url, auth, "DELETE", path)


# --- Search (JQL) ---

# Jira Cloud v3: GET /rest/api/3/search/jql with jql, maxResults, nextPageToken (query params).
async def search_issues(
    base_url: str,
    auth: str,
    jql: str,
    max_results: int = 50,
    next_page_token: str | None = None,
    fields: list[str] | None = None,
) -> dict:
    """
    Search issues by JQL. Uses GET /rest/api/3/search/jql.
    Returns { "issues": [...], "total", "maxResults", "nextPageToken" }.
    """
    params: dict[str, Any] = {
        "jql": jql.strip(),
        "maxResults": min(max(1, max_results), 100),
    }
    if next_page_token:
        params["nextPageToken"] = next_page_token
    if fields:
        params["fields"] = ",".join(fields)
    return await _request(
        base_url, auth, "GET", "/rest/api/3/search/jql", params=params
    )
