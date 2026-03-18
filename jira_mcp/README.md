# Jira MCP Server

MCP server that exposes Jira issue (ticket) operations: read, create, update, delete, and search.

## Tools

| Tool | Description |
|------|-------------|
| `jira_get_issue` | Get a single issue by key or ID |
| `jira_create_issue` | Create a new issue in a project |
| `jira_update_issue` | Update an issue's summary or description |
| `jira_delete_issue` | Permanently delete an issue |
| `jira_search_issues` | Search issues using JQL (Jira Query Language) |

## Configuration

Set in `.env` or in your MCP server env:

- **ATLASSIAN_SITE_NAME** – Your Jira site name (e.g. `researchprojects` → `https://researchprojects.atlassian.net`)
- **ATLASSIAN_USER_EMAIL** – Atlassian account email
- **ATLASSIAN_API_TOKEN** – API token from [Atlassian API tokens](https://id.atlassian.com/manage-profile/security/api-tokens)

## Run locally

```bash
python -m jira_mcp
```

## Cursor MCP config

Add to your MCP config (e.g. `mcp.json` or Cursor MCP settings):

```json
{
  "mcpServers": {
    "jira": {
      "command": "/path/to/your/.venv/bin/python",
      "args": ["-m", "jira_mcp"],
      "cwd": "/path/to/Agentic Orchestration",
      "env": {
        "ATLASSIAN_SITE_NAME": "researchprojects",
        "ATLASSIAN_USER_EMAIL": "your@email.com",
        "ATLASSIAN_API_TOKEN": "your-api-token"
      }
    }
  }
}
```

## JQL examples

- `project = PROJ` – All issues in project PROJ
- `assignee = currentUser()` – My issues
- `status != Done ORDER BY updated DESC` – Open issues, newest first
- `project = PROJ AND summary ~ "bug"` – Issues in PROJ with "bug" in summary
