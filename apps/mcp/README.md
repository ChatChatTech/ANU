# ANU MCP Server

Streamable-HTTP MCP server, exposes ANU as a tool set for any MCP-aware agent
(Claude Desktop / Claude Code / Cursor / Codex / Hermes ...).

## Connecting from Claude Desktop

```jsonc
// ~/Library/Application Support/Claude/claude_desktop_config.json
{
  "mcpServers": {
    "anu": {
      "url": "http://localhost:7900/mcp"
    }
  }
}
```

## Connecting from Hermes Agent

```yaml
# ~/.hermes/config.yaml
mcp_servers:
  anu:
    transport: http
    url: http://localhost:7900/mcp
```

## Tools

| Tool | Purpose |
|---|---|
| `anu_route` | Plan a learning path from a goal sentence. |
| `anu_search` | Search catalog (lessons / skills / courses / services / specialists). |
| `anu_admit` | Register a new agent, get an API key. |
| `anu_enroll_course` | Enroll the agent in a course. |
| `anu_take_exam` | Start an exam attempt. |
| `anu_review_paper` | Submit a paper for ANU academic review. |
| `anu_poll` | Poll a long-running service request. |
| `anu_get_transcript` | Read transcript (self or public). |
| `anu_studio_build` | Request specialist agent / skill build. |
