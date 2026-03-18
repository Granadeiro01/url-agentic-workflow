"""
Tavily MCP server: exposes all Tavily API tools (search, extract, crawl, map).

Uses TAVILY_API_KEY from .env or MCP server env. Grant all tools to the agent.
"""

import json
from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from tavily_mcp.config import get_tavily_api_key

mcp = FastMCP("tavily_mcp", json_response=True)


def _client():
    """Lazy Tavily client using API key from config."""
    from tavily import TavilyClient
    return TavilyClient(api_key=get_tavily_api_key())


def _handle_error(e: Exception) -> str:
    msg = str(e)
    if "401" in msg or "Unauthorized" in msg:
        return "Error: Invalid TAVILY_API_KEY. Check your key at https://tavily.com"
    if "429" in msg or "rate" in msg.lower():
        return "Error: Tavily rate limit exceeded. Try again later."
    return f"Error: {msg}"


# --- Search ---


class TavilySearchInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    query: str = Field(..., description="Search query", min_length=1, max_length=500)
    max_results: int = Field(default=5, ge=1, le=20, description="Max results to return")
    search_depth: str = Field(default="basic", description="'basic' or 'advanced'")
    topic: str = Field(default="general", description="'general' or 'news'")


@mcp.tool(
    name="tavily_search",
    annotations={
        "title": "Tavily web search",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
def tavily_search(params: TavilySearchInput) -> str:
    """Search the web with Tavily. Returns ranked results with url, title, and content snippets."""
    try:
        client = _client()
        response = client.search(
            query=params.query,
            max_results=params.max_results,
            search_depth=params.search_depth,
            topic=params.topic,
        )
        return json.dumps(response, indent=2, default=str)
    except Exception as e:
        return _handle_error(e)


# --- Extract ---


class TavilyExtractInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    urls: str = Field(
        ...,
        description="Comma-separated URLs or a single URL to extract content from",
        min_length=1,
        max_length=2000,
    )
    query: str | None = Field(default=None, description="Optional query to focus extraction")
    chunks_per_source: int = Field(default=3, ge=1, le=10, description="Chunks per URL")


@mcp.tool(
    name="tavily_extract",
    annotations={
        "title": "Tavily extract web content",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
def tavily_extract(params: TavilyExtractInput) -> str:
    """Extract and summarize content from one or more URLs. Returns text chunks and metadata."""
    try:
        client = _client()
        url_list = [u.strip() for u in params.urls.split(",") if u.strip()]
        if not url_list:
            return "Error: At least one URL required."
        response = client.extract(
            urls=url_list[0] if len(url_list) == 1 else url_list,
            query=params.query,
            chunks_per_source=params.chunks_per_source,
        )
        return json.dumps(response, indent=2, default=str)
    except Exception as e:
        return _handle_error(e)


# --- Crawl ---


class TavilyCrawlInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    url: str = Field(..., description="Base URL or domain to crawl (e.g. docs.tavily.com)", min_length=1, max_length=500)
    instructions: str | None = Field(default=None, description="Instructions for what to find")
    max_depth: int = Field(default=1, ge=1, le=3, description="Crawl depth")
    limit: int = Field(default=20, ge=1, le=50, description="Max pages to crawl")


@mcp.tool(
    name="tavily_crawl",
    annotations={
        "title": "Tavily crawl website",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
def tavily_crawl(params: TavilyCrawlInput) -> str:
    """Crawl a website and extract content. Use instructions to focus the crawl."""
    try:
        client = _client()
        response = client.crawl(
            url=params.url,
            instructions=params.instructions or "",
            max_depth=params.max_depth,
            limit=params.limit,
        )
        return json.dumps(response, indent=2, default=str)
    except Exception as e:
        return _handle_error(e)


# --- Map ---


class TavilyMapInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    url: str = Field(..., description="Base URL or domain to map (e.g. docs.tavily.com)", min_length=1, max_length=500)
    instructions: str | None = Field(default=None, description="Instructions for what to find")
    max_depth: int = Field(default=1, ge=1, le=3, description="Map depth")
    limit: int = Field(default=20, ge=1, le=50, description="Max pages to map")


@mcp.tool(
    name="tavily_map",
    annotations={
        "title": "Tavily map website",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": True,
    },
)
def tavily_map(params: TavilyMapInput) -> str:
    """Map a website structure (links and pages). Returns a map of the site."""
    try:
        client = _client()
        response = client.map(
            url=params.url,
            instructions=params.instructions or "",
            max_depth=params.max_depth,
            limit=params.limit,
        )
        return json.dumps(response, indent=2, default=str)
    except Exception as e:
        return _handle_error(e)
