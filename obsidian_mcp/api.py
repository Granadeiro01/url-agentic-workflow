"""
Obsidian Local REST API client (read-only operations).

Uses OBSIDIAN_API_URL and OBSIDIAN_API_KEY. Auth: Bearer token.
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


def _encode_path(path: str) -> str:
    """URL-encode each segment of an API path (handles spaces, special chars)."""
    return "/" + "/".join(
        urllib.parse.quote(seg, safe="") for seg in path.strip("/").split("/") if seg
    ) + ("/" if path.endswith("/") else "")


def _request(
    base_url: str,
    api_key: str,
    method: str,
    path: str,
    *,
    query: dict[str, str] | None = None,
    body: str | None = None,
) -> Any:
    base = base_url.rstrip("/")
    url = f"{base}{_encode_path(path)}"
    if query:
        q = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in query.items())
        url = f"{url}?{q}"
    req = urllib.request.Request(
        url,
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
        },
    )
    if body:
        req.data = body.encode("utf-8")
        req.add_header("Content-Type", "text/plain; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            ct = resp.headers.get("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
            if "application/json" in ct:
                return json.loads(raw)
            return raw
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(body)
            msg = err.get("message", body)
        except Exception:
            msg = body or str(e)
        raise RuntimeError(f"Obsidian API error ({e.code}): {msg}") from e


def list_notes(
    base_url: str,
    api_key: str,
    folder: str = "",
    recursive: bool = True,
) -> list[dict]:
    """
    List markdown notes. folder is path relative to vault (e.g. "" or "Projects").
    Returns list of {path, name}.
    """
    # API lists one level; we recurse and collect .md files
    def list_dir(prefix: str) -> list[dict]:
        path = f"/vault/{prefix}/" if prefix else "/vault/"
        out: list[dict] = []
        data = _request(base_url, api_key, "GET", path)
        if not isinstance(data, dict) or "files" not in data:
            return out
        for name in data.get("files", []):
            if name.endswith(".md"):
                rel = f"{prefix}/{name}" if prefix else name
                out.append({"path": rel, "name": name.removesuffix(".md")})
            elif recursive and name.endswith("/"):
                sub = name.removesuffix("/")
                rel_prefix = f"{prefix}/{sub}" if prefix else sub
                out.extend(list_dir(rel_prefix))
        return out

    prefix = folder.strip().strip("/").replace("\\", "/") if folder else ""
    items = list_dir(prefix)
    return sorted(items, key=lambda x: x["path"])


def read_note(base_url: str, api_key: str, path: str) -> str:
    """Read a note's content. path is relative to vault (e.g. 'Projects/foo.md')."""
    path = path.strip().lstrip("/").replace("\\", "/")
    if not path:
        raise ValueError("Note path cannot be empty")
    if not path.endswith(".md"):
        path = f"{path}.md"
    encoded = _encode_path(f"/vault/{path}")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}{encoded}",
        method="GET",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "text/markdown",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise FileNotFoundError(f"Note not found: {path}") from e
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Obsidian API error ({e.code}): {body}") from e


def search_vault(
    base_url: str,
    api_key: str,
    query: str,
    context_length: int = 100,
) -> list[dict]:
    """
    Simple full-text search. Returns list of {path, snippet} with match context.
    """
    query = query.strip()
    if not query:
        return []
    data = _request(
        base_url,
        api_key,
        "POST",
        "/search/simple/",
        query={"query": query, "contextLength": str(context_length)},
    )
    if not isinstance(data, list):
        return []
    out = []
    for item in data:
        path = item.get("filename", "")
        matches = item.get("matches", [])
        snippet = ""
        if matches:
            m = matches[0]
            snippet = m.get("context", m.get("match", ""))
        out.append({"path": path, "snippet": snippet[:200]})
    return sorted(out, key=lambda x: x["path"])
