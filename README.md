# CiteScope AI — Intelligent Research Discovery, Citation Analysis & Research Gap Explorer

<p align="center">
  <strong>B.Tech 3rd Semester Mini Project</strong><br>
  Evidence-First Academic Research Suite (Web Platform + Standalone Windows Executable + Android Companion + MCP Server)
</p>

---

## 🌟 Overview & Core Value Proposition

Researchers and students spend significant time switching across fragmented academic tools—searching across scattered indexes, manually comparing methodologies, tracking citation networks, and encountering paywalled articles.

**CiteScope AI** unifies these workflows into an open-access academic research suite featuring:

1. **Light Academic Interface:** A publication-grade, white-first scholarly interface utilizing clean typography (`Newsreader`, `Inter`), dark graphite text (`#0f172a`), soft-grey surfaces (`#f8fafc`), hairline borders (`#e2e8f0`), academic blue accents (`#2563eb`), and semantic status badges.
2. **Multi-Source Scholarly Search Federation:** Queries OpenAlex, Crossref REST API (publisher DOIs across IEEE, Springer Nature, Elsevier, ACM, Wiley, Oxford), and the arXiv canonical repository (open-access STEM preprints with full abstracts and PDFs), with automatic fallback to an offline benchmark catalog.
3. **Provider-Based Full-Text Resolver (Legitimate Open Access):** Integrates documented academic APIs—**Unpaywall REST API v2**, **arXiv canonical preprints** (including both modern `YYMM.NNNNN` and legacy `archive/YYMMNNN` identifiers), **Europe PMC / PubMed Central**, and **OpenAlex**—to distinguish verified Open Access PDFs from subscription-only landing pages without paywall bypassing.
4. **Evidence-Grounded Consensus Meter & 3-Stat Synthesis:** Computes empirical stance distribution (% Supporting, % Neutral/Mixed, % Disputing) directly across retrieved study abstracts, switching automatically between claim-verification mode (for research questions) and topic-synthesis mode (for keyword queries).
5. **Multi-Paper Comparison Matrix:** Dynamically extracts Core Problem, Methodology / Architecture, Datasets / Benchmarks, Key Findings, and Stated Limitations across selected papers, with custom columns, row deletion, and CSV export.
6. **Citation Lineage & Intent Network:** Interactive SVG graph with pan/zoom, Orbit Lineage and Timeline Flow modes, and directed citation relationships categorized by sentiment intent:
   - 🟢 **Supporting** (corroborates findings)
   - 🔴 **Contrasting** (reports conflicting results or trade-offs)
   - ⚪ **Mentioning** (background contextual citation)
7. **Automated Research Gap & Frontier Radar:** Clusters recurring methodological limitations, surfaces contradicting study pairs, and proposes untested research intersections.
8. **Split-View Paper Reader & Grounded Copilot:** Side-by-side paper inspection with deterministic local sentence extraction and optional external LLM API support (Google Gemini, OpenAI, Anthropic APIs via user-provided session headers).
9. **Native Android Companion App:** Kotlin + Jetpack Compose + Material 3 client with Room SQLite offline caching (`./android`).
10. **Standalone Desktop Executable (`CiteScope.exe`):** Bundles the FastAPI backend and compiled React frontend into a single double-clickable Windows executable built via GitHub Actions (`windows-latest`), alongside a portable Python desktop launcher (`desktop_app.py`).
11. **Standalone Model Context Protocol (MCP) Server:** Exposes CiteScope's 8 academic tools over standard JSON-RPC 2.0 `stdio`.

---

## 📖 Presentation & Viva Defense Guide
For seminar slides and evaluation viva preparation, refer to:
👉 [PRESENTATION_GUIDE.md](./PRESENTATION_GUIDE.md) — system architecture diagram, feature-by-feature technical breakdown, and viva questions with answers.

---

## 📁 Repository Structure

```
citescope/
├── web/                              # Vite + React + TypeScript Web Application
│   ├── src/
│   │   ├── App.tsx                   # Light academic interface across all 5 research tabs
│   │   ├── index.css                 # Responsive design tokens, mobile navigation & layout
│   │   └── main.tsx                  # React root entry point
│   ├── index.html                    # Fonts & page metadata
│   └── package.json                  # Frontend dependencies (react, lucide-react, vite, ts)
│
├── backend/                          # Python FastAPI Asynchronous Services
│   ├── main.py                       # REST API routes, validation & synthesis endpoints
│   ├── requirements.txt              # Backend dependencies (fastapi, uvicorn, httpx, pydantic)
│   ├── services/
│   │   ├── openalex.py               # OpenAlex, Crossref, arXiv federation & offline fallback
│   │   ├── analyzer.py               # Consensus meter, matrix extractor, graph & gap engine
│   │   ├── resolver.py               # arXiv ID parser, Unpaywall v2 & Europe PMC resolver
│   │   └── ai_providers.py           # Optional API adapter (Local NLP default + BYOK APIs)
│   └── tests/
│       └── test_report_regressions.py # Automated regression test suite
│
├── desktop_app.py                    # Standalone desktop server & browser launcher
├── .github/workflows/
│   └── build-windows-exe.yml         # Automated Windows .exe & submission ZIP workflow
│
├── mcp_server/                       # Standalone Model Context Protocol (MCP) Server
│   ├── server.py                     # JSON-RPC 2.0 stdio server exposing 8 academic tools
│   ├── test_mcp.py                   # Protocol verification script
│   └── README.md                     # MCP server usage guide
│
├── android/                          # Native Android Jetpack Compose Companion App
│   ├── build.gradle.kts              # Root Gradle configuration
│   ├── settings.gradle.kts           # Project settings
│   └── app/                          # Compose UI, Room SQLite DAO & Retrofit client
│
├── vercel.json                       # Multi-service Vercel deployment configuration
└── README.md                         # Project documentation and setup guide
```

---

## 🚀 Getting Started

### 1. Prerequisites
- **Node.js**: v18+
- **Python**: 3.10+
- **Android Studio** (optional, for editing or compiling the Android app)

---

### 2. Running the FastAPI Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive Swagger API docs: `http://localhost:8000/docs`

#### Key Backend Endpoints:
- `GET /api/health` — Service health and active providers
- `GET /api/search?q={query}&page={page}&per_page={per_page}` — Federated literature search (`per_page` validated 1–50) + consensus + OA status
- `GET /api/resolve?doi={doi}&paper_id={id}` — Verified OA full-text resolver (supports modern & legacy arXiv IDs, Unpaywall, Europe PMC)
- `GET /api/consensus?q={question}` — Empirical consensus percentage breakdown
- `POST /api/matrix/extract` — Multi-paper comparison matrix generator
- `GET /api/citations/graph?topic={topic}` — Sentiment-colored citation graph adjacency
- `GET /api/research-gaps?topic={topic}` — Limitation clusters, conflicts & research frontiers
- `POST /api/copilot/chat` — Grounded Q&A with deterministic local NLP default and optional BYOK headers
- `GET /api/ai/providers` — List supported reasoning providers
- `POST /api/ai/test` — Provider credential check

#### Running Backend Tests:
```bash
PYTHONPATH=backend python -m unittest discover -s backend/tests -v
```

---

### 3. Running the Web Application
```bash
cd web
npm install
npm run dev
```
Open `http://localhost:5173/` in your browser.

To create a production build:
```bash
npm run build
```

---

### 4. Standalone Desktop Mode & Windows `.exe`
After building the frontend (`cd web && npm run build`), run the unified desktop launcher using the backend virtual environment:
```bash
python desktop_app.py
```
This serves both the compiled React frontend and FastAPI API from a single local server and automatically opens your default web browser.

For Windows submission and demonstration without requiring Python or Node.js installed:
- Pushes to `master` trigger [build-windows-exe.yml](.github/workflows/build-windows-exe.yml) on `windows-latest` via PyInstaller to compile `CiteScope.exe` and package a clean source archive (`CiteScope_College_Submission.zip`).
- Both deliverables are attached to GitHub Actions workflow artifacts and the `v1.0-win` GitHub Release.

---

### 5. Running the MCP Server
CiteScope includes a JSON-RPC 2.0 `stdio` server under `mcp_server/`:

```bash
python mcp_server/server.py
```

To run the MCP protocol verification test (with backend environment active):
```bash
python mcp_server/test_mcp.py
```

#### Generic MCP Client Configuration (`stdio`):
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

Exposed Tools:
- `citescope_search_papers`: Scholarly literature discovery
- `citescope_get_paper`: Metadata and abstract retrieval
- `citescope_resolve_fulltext`: Verified OA full-text resolution
- `citescope_consensus`: Empirical evidence consensus calculation
- `citescope_extract_matrix`: Multi-paper comparison matrix
- `citescope_citation_graph`: Citation sentiment network
- `citescope_research_gaps`: Limitation clusters and open frontiers
- `citescope_user_library`: Scoped search of saved research library

---

### 6. Running the Native Android Application
Open the `./android` folder in **Android Studio**:
1. Sync Gradle files.
2. Select an Android Emulator (API 26+) or connected physical device.
3. Click **Run 'app'** (`Shift + F10`) to build and deploy.

---

## 📜 Academic Integrity & License
CiteScope AI is developed as a **B.Tech 3rd Semester Mini Project** under the MIT License. It uses documented public academic APIs (OpenAlex, Crossref, Unpaywall API v2, Europe PMC, and arXiv) and does not bypass paywalls or scrape unauthorized sources.
