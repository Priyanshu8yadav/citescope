# CiteScope AI - Model Context Protocol (MCP) Server

A standalone, authenticated JSON-RPC 2.0 MCP server that exposes CiteScope's research discovery, consensus analysis, full-text resolution, and personal library exploration tools over standard `stdio` transport to any compatible MCP client.

## Capabilities & Exposed Tools

1. **`citescope_search_papers`**: Search peer-reviewed literature across OpenAlex and arXiv.
2. **`citescope_get_paper`**: Retrieve detailed paper metadata, citation count, venue, and decoded abstract.
3. **`citescope_resolve_fulltext`**: Legitimate, verified Open Access PDF resolution via Unpaywall v2, arXiv, and Europe PMC with license verification.
4. **`citescope_consensus`**: Stance consensus (% Yes, % Contested, % Neutral) across empirical studies.
5. **`citescope_extract_matrix`**: Multi-paper comparison across problems, methods, datasets, and limitations.
6. **`citescope_citation_graph`**: Real citation network traversal with intent labels (Supporting, Contrasting, Mentioning).
7. **`citescope_research_gaps`**: Limitation cluster and frontier detection.
8. **`citescope_user_library`**: Scoped search of authenticated user's saved research library.

---

## Client Integration Guide

### 1. Standard JSON-RPC 2.0 `stdio` Configuration
Add this entry to your MCP-compatible client configuration file:

```json
{
  "mcpServers": {
    "citescope": {
      "command": "<path-to-citescope>/backend/venv/bin/python",
      "args": [
        "<path-to-citescope>/mcp_server/server.py"
      ],
      "env": {
        "CITESCOPE_API_BASE": "http://localhost:8000"
      }
    }
  }
}
```

### 2. Relative Workspace Configuration (Windows / Linux / macOS)
In any IDE or CLI client supporting `stdio` MCP servers, configure:
- **Command:** `backend/venv/bin/python` (Windows: `backend\venv\Scripts\python.exe`)
- **Arguments:** `mcp_server/server.py`
- **Environment:** `CITESCOPE_API_BASE=http://localhost:8000`

### 3. Verification
Run the integrated MCP test suite:
```bash
backend/venv/bin/python mcp_server/test_mcp.py
```

### 4. Authentication & Data Grounding Note
- Running this MCP server interfaces directly with your CiteScope backend instance.
- **Library Scoping:** Personal library tools require a valid `user_token`.
- **Zero Fabrication:** Paper links and licenses are verified against official academic APIs without fabricated URLs.
- **API Credentials:** Any optional external inference features require your own API provider credentials; deterministic search and extraction run locally without external keys.
