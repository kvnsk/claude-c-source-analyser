# C Source Code Analyzer - Technical Architecture & Framework Selection

## Executive Summary

This document specifies the **lightweight technology stack** for a C source code analyzer dashboard, optimized for:
- **Hardware**: i5 dual-core, 8GB DDR3 RAM running on WSL
- **Philosophy**: Keep it simple, long-term maintainability, minimal dependencies
- **Deployment**: Single developer tool, local execution, no external services

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Browser / Web Client                        │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     │ HTTP/JSON
                     │
┌────────────────────▼────────────────────────────────────────────┐
│              Frontend (React + Vite)                            │
│  - Dashboard, charts, file browser, issue viewer               │
│  - Lightweight bundle (~2-3MB gzipped)                         │
└────────────────────┬────────────────────────────────────────────┘
                     │
                     │ REST API (JSON)
                     │
┌────────────────────▼────────────────────────────────────────────┐
│           Backend (Python FastAPI)                              │
│  - API endpoints, analysis orchestration                        │
│  - Tool execution and output parsing                            │
│  - ~100-120MB RAM idle                                          │
└──┬──────────────────┬──────────────────────┬────────────────────┘
   │                  │                      │
   │                  │                      │
   ▼                  ▼                      ▼
┌─────────────┐ ┌──────────────┐ ┌──────────────────┐
│  SQLite DB  │ │ Static Files │ │ Analysis Tools   │
│  Analysis   │ │ (project src)│ │ (gcc, cppcheck,  │
│  Results    │ │              │ │  clang, etc.)    │
└─────────────┘ └──────────────┘ └──────────────────┘
```

---

## Frontend Framework Selection

### Chosen: **React 18 + Vite**

#### Why React?
✅ **Pros:**
- Largest ecosystem for dashboards (recharts, plotly, d3)
- Excellent TypeScript support (optional but helpful)
- Component-based structure matches dashboard requirements
- Fast development iteration with Vite HMR (hot module reload)
- Active community, extensive tutorials

❌ **Cons:**
- Larger than alternatives (but still reasonable with Vite)
- Learning curve for new developers

#### Why Vite (not Create React App)?
✅ **Vite advantages:**
- 10-20x faster dev server startup (no webpack bundling)
- Production bundle: ~2-3MB (vs ~5-6MB with CRA)
- ES modules native (no transpilation overhead)
- Minimal configuration, sane defaults

**Alternatives considered:**
- ❌ **Vue 3**: Good alternative, ~same bundle size, but React has better chart libraries
- ❌ **Plain HTML + htmx**: Too bare-bones for rich dashboard interactions
- ❌ **Svelte**: Smaller bundles, but smaller ecosystem for visualizations

---

### Frontend Dependencies (Minimal)

**Core Libraries:**
```json
{
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "axios": "^1.6.0"        // HTTP client (2KB gzip)
}
```

**Chart/Visualization:**
```json
{
  "recharts": "^2.10.0"      // Lightweight charts (50KB gzip)
}
```

**Optional UI & Styling:**
```json
{
  "tailwindcss": "^3.3.0",    // Utility CSS (optional, ~15KB gzip)
  "classnames": "^2.3.2"      // Class utility (1KB gzip)
}
```

**Development Only:**
```json
{
  "vite": "^5.0.0",
  "@vitejs/plugin-react": "^4.1.0"
}
```

**Total production bundle: ~8-10MB (unminified), ~2-3MB gzipped over network**

---

## Backend Framework Selection

### Chosen: **Python FastAPI + Uvicorn**

#### Why FastAPI?
✅ **Pros:**
- Modern, async-first (handles concurrent requests efficiently)
- Built-in Swagger/OpenAPI documentation
- Pydantic validation (automatic JSON schema validation)
- Fast execution (near-Django speed, much lighter)
- Excellent for I/O-bound tasks (running subprocesses, database queries)

✅ **Lightweight footprint:**
- Framework: 100-150MB total installed size
- Runtime: 80-120MB idle memory
- Startup time: 2-3 seconds
- Single-threaded server can handle 100+ requests/second

❌ **Cons:**
- Requires Python runtime (not a problem for data analysis tools)
- Async learning curve (but documentation is clear)

**Alternatives considered:**
- ❌ **Flask**: Too minimal; missing validation layer
- ❌ **Django**: Too heavy (~500MB installed, 300MB+ RAM idle)
- ❌ **Go (Gin/Echo)**: Smaller footprint, but C code analysis tools are Python-based; marshaling between languages adds complexity
- ❌ **Node.js/Express**: JavaScript ecosystem has fewer static analysis tools

#### Why Uvicorn (not Gunicorn/uWSGI)?

✅ **Uvicorn advantages:**
- ASGI server (native async support)
- Single process sufficient for single-developer tool
- ~10MB RAM overhead
- No extra process management needed

**For local development:**
```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

**For production:**
```bash
uvicorn main:app --workers 2 --host 0.0.0.0 --port 8000
```

---

### Backend Dependencies (Minimal)

**Core:**
```
fastapi==0.104.0          # Web framework (~15MB installed)
uvicorn==0.24.0           # ASGI server (~5MB)
pydantic==2.4.0           # Data validation (~10MB)
```

**Database:**
```
sqlite3                    # Built-in, no installation needed
sqlalchemy==2.0.0          # Optional ORM (~20MB), OR use raw SQL
```

**Analysis Tools Integration:**
```
# No external Python libs needed! Tools (gcc, cppcheck, etc.)
# are called via subprocess. They're already installed on system.
```

**Optional:**
```
python-multipart==0.0.6    # For file uploads (~1MB)
python-dateutil==2.8.2     # Date utilities (~2MB)
```

**Total backend deps: ~50-70MB installed, but mostly one-time**

---

### Backend Project Structure

```
backend/
├── main.py                    # FastAPI app entry point (100 lines)
├── routes/
│   ├── __init__.py
│   ├── analysis.py            # POST/GET /api/analyze endpoints
│   ├── files.py               # GET /api/files endpoints
│   └── metrics.py             # GET /api/metrics endpoints
├── core/
│   ├── analyzer.py            # Main analysis orchestrator
│   ├── parsers/
│   │   ├── gcc_parser.py      # Parse GCC output
│   │   ├── cppcheck_parser.py # Parse Cppcheck XML
│   │   ├── clang_parser.py    # Parse Clang output
│   │   └── __init__.py
│   └── tools.py               # Subprocess execution, tool detection
├── models/
│   ├── schemas.py             # Pydantic models for validation
│   └── database.py            # SQLAlchemy ORM (optional) or raw SQL
├── database.py                # SQLite connection, schema creation
├── config.py                  # Configuration loader
├── requirements.txt
└── .env (git-ignored)
```

---

## Database: SQLite

### Why SQLite?

✅ **Advantages:**
- Zero configuration (single file)
- ACID-compliant (safe for analysis results)
- No separate daemon process
- Excellent query performance for dashboard-scale data
- Easy backups (just copy the file)
- Built-in with Python (`sqlite3` module)

❌ **Cons:**
- Not suitable for high-concurrency write scenarios (but our use case is single-writer, many readers)

### Schema Design (Simplified for Performance)

```sql
-- Analysis run metadata
CREATE TABLE IF NOT EXISTS analysis_runs (
  id TEXT PRIMARY KEY,
  project_path TEXT NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
  status TEXT DEFAULT 'queued',
  total_files INTEGER,
  total_issues INTEGER,
  duration_seconds REAL
);

-- Scanned files
CREATE TABLE IF NOT EXISTS files (
  id TEXT PRIMARY KEY,
  analysis_id TEXT NOT NULL,
  file_path TEXT NOT NULL,
  file_size INTEGER,
  lines_of_code INTEGER,
  last_analyzed DATETIME,
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id),
  UNIQUE(file_path, analysis_id)
);

-- Issues/warnings found
CREATE TABLE IF NOT EXISTS issues (
  id TEXT PRIMARY KEY,
  analysis_id TEXT NOT NULL,
  file_id TEXT NOT NULL,
  tool TEXT NOT NULL,
  severity TEXT NOT NULL,
  category TEXT NOT NULL,
  line_number INTEGER,
  column_number INTEGER,
  message TEXT NOT NULL,
  suggestion TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id),
  FOREIGN KEY(file_id) REFERENCES files(id)
);

-- Indexes for fast queries
CREATE INDEX IF NOT EXISTS idx_issues_analysis ON issues(analysis_id);
CREATE INDEX IF NOT EXISTS idx_issues_file ON issues(file_id);
CREATE INDEX IF NOT EXISTS idx_issues_tool ON issues(tool);
CREATE INDEX IF NOT EXISTS idx_issues_severity ON issues(severity);
CREATE INDEX IF NOT EXISTS idx_files_analysis ON files(analysis_id);
```

### Size Estimates
- **Typical project** (100 files, 50K LOC, 500 issues): ~2-5MB database
- **Large project** (1000 files, 500K LOC, 5000 issues): ~20-50MB
- **SQLite performance**: Fast (<100ms) queries even at 50MB

---

## Integration with Static Analysis Tools

### Execution Strategy

**Don't reinvent the wheel.** Use system-installed tools via subprocess:

```python
import subprocess
import json
import re

async def run_gcc(file_path: str) -> List[Issue]:
    """Execute GCC with warnings, parse output."""
    cmd = [
        "gcc",
        "-Wall", "-Wextra", "-Wpedantic",
        "-fno-color-diagnostics",  # No ANSI color codes
        "-c", file_path,           # Compile only, don't link
    ]
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            text=True
        )
        # Parse stderr for warnings
        issues = parse_gcc_output(result.stderr)
        return issues
    except subprocess.TimeoutExpired:
        return [Issue(severity="error", message="GCC timeout")]
    except FileNotFoundError:
        return [Issue(severity="error", message="GCC not installed")]

def parse_gcc_output(stderr: str) -> List[Issue]:
    """Extract warnings from GCC stderr."""
    pattern = r'(.+?):(\d+):(\d+): (warning|error): (.+)'
    issues = []
    for match in re.finditer(pattern, stderr):
        file_path, line, col, severity, message = match.groups()
        issues.append(Issue(
            file=file_path,
            line=int(line),
            column=int(col),
            tool="gcc",
            severity=severity.lower(),
            category=categorize_gcc_warning(message),
            message=message
        ))
    return issues
```

### Tool Installation (User Responsibility)

The dashboard assumes tools are installed on the system:

```bash
# Debian/Ubuntu
sudo apt-get install build-essential gcc g++ cppcheck clang

# macOS
brew install gcc cppcheck llvm

# Windows (WSL)
sudo apt-get install build-essential gcc cppcheck clang
```

### Tool Detection

Backend automatically detects available tools:

```python
import shutil

AVAILABLE_TOOLS = {
    "gcc": shutil.which("gcc") is not None,
    "cppcheck": shutil.which("cppcheck") is not None,
    "clang": shutil.which("clang") is not None,
}
```

---

## API Design (Minimal, Functional)

### Endpoints (No bloat)

```
POST /api/analyze
  Start new analysis
  Request: { project_path: string, tools: string[] }
  Response: { analysis_id: string }

GET /api/analyses
  List all analysis runs
  Response: [ { id, timestamp, total_issues, status } ]

GET /api/analysis/{id}
  Get analysis results
  Response: { status, total_files, total_issues, by_tool, by_severity }

GET /api/analysis/{id}/files
  List files in analysis
  Response: [ { file_path, issue_count, severity_distribution } ]

GET /api/analysis/{id}/files/{file_id}/issues
  Get all issues in a file
  Response: [ { line, column, tool, severity, message } ]

GET /api/summary
  Dashboard summary (all analyses)
  Response: { recent_runs, total_projects, issues_by_severity }

GET /api/health
  Server health check
  Response: { status: "ok", available_tools: [] }
```

### Response Format (JSON)

```json
{
  "analysis_id": "abc-123",
  "status": "completed",
  "timestamp": "2024-01-15T10:30:00Z",
  "total_files": 45,
  "total_issues": 234,
  "by_severity": {
    "error": 12,
    "warning": 145,
    "style": 77
  },
  "by_tool": {
    "gcc": 89,
    "cppcheck": 145
  },
  "files": [
    {
      "file_path": "src/main.c",
      "issue_count": 5,
      "severity_distribution": {
        "warning": 3,
        "style": 2
      }
    }
  ]
}
```

---

## Frontend Components (Simple, Reusable)

### Folder Structure
```
frontend/src/
├── App.jsx                    # Main entry point
├── components/
│   ├── Dashboard.jsx          # Overview cards + charts
│   ├── FileList.jsx           # Sortable file table
│   ├── FileDetail.jsx         # Issues for single file
│   ├── IssueTable.jsx         # Reusable issue table
│   ├── Charts/
│   │   ├── SeverityPie.jsx    # Pie chart
│   │   ├── ToolBar.jsx        # Bar chart by tool
│   │   └── Timeline.jsx       # Issues over time
│   └── Common/
│       ├── Header.jsx         # Top nav
│       ├── Spinner.jsx        # Loading indicator
│       └── Card.jsx           # Reusable card wrapper
├── pages/
│   ├── Home.jsx               # Landing page
│   ├── Analysis.jsx           # Results view
│   └── NotFound.jsx           # 404
├── services/
│   └── api.js                 # Axios client for backend
├── hooks/
│   └── useAnalysis.js         # Data fetching + caching
├── styles/
│   └── App.css                # Global styles
└── index.html
```

### Component Example: Dashboard

```jsx
import { useState, useEffect } from 'react';
import { BarChart, PieChart } from 'recharts';
import axios from 'axios';

export function Dashboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    axios.get('/api/summary')
      .then(res => setData(res.data))
      .catch(err => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div>Loading...</div>;
  if (!data) return <div>No data</div>;

  return (
    <div className="dashboard">
      <div className="cards">
        <Card title="Total Issues" value={data.total_issues} />
        <Card title="Files Analyzed" value={data.total_files} />
        <Card title="Errors" value={data.by_severity.error} color="red" />
      </div>
      <div className="charts">
        <PieChart data={data.by_severity} />
        <BarChart data={data.by_tool} />
      </div>
    </div>
  );
}
```

---

## Deployment & Runtime

### Development Environment

**Terminal 1: Backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

**Terminal 2: Frontend**
```bash
cd frontend
npm install
npm run dev
```

**Access:** `http://localhost:5173`

### Production Build

```bash
# Frontend
cd frontend
npm run build
# Outputs to dist/ folder (~2MB)

# Backend: Copy dist to backend/static/
cp -r dist/* ../backend/static/

# Run single command:
uvicorn main:app --host 0.0.0.0 --port 8000
```

**Access:** `http://localhost:8000`

---

## Performance Targets (And How to Achieve Them)

### Memory Usage

| Component | Target | How to Achieve |
|-----------|--------|----------------|
| Frontend (idle) | <20MB | Vite production build + lazy loading |
| Backend (idle) | <120MB | FastAPI + Uvicorn overhead |
| SQLite | <50MB | Indexed queries, no unnecessary joins |
| **Total** | **<250MB** | Meets requirement comfortably |

### Analysis Speed

| Scenario | Target | How to Achieve |
|----------|--------|----------------|
| Small project (50 files) | <5s | Tool parallelization + no network I/O |
| Medium (200 files) | <15s | Incremental analysis (skip unchanged files) |
| Large (500+ files) | <30s | Concurrent tool execution, batch queries |

### Dashboard Response Time

| Action | Target |
|--------|--------|
| Page load | <1s |
| Drill into file | <200ms |
| Apply filter | <100ms |
| Export results | <500ms |

---

## Testing Strategy

### Unit Tests

**Backend:**
```python
# tests/test_parsers.py
def test_gcc_parser():
    stderr = "main.c:5:10: warning: unused variable 'x'"
    issues = parse_gcc_output(stderr)
    assert len(issues) == 1
    assert issues[0].line == 5
```

**Frontend:**
```javascript
// __tests__/Dashboard.test.jsx
import { render, screen } from '@testing-library/react';
import Dashboard from '../components/Dashboard';

test('renders dashboard cards', () => {
  render(<Dashboard />);
  expect(screen.getByText('Total Issues')).toBeInTheDocument();
});
```

### Integration Tests

```python
# tests/test_api.py
async def test_analyze_endpoint(client):
    response = client.post(
        "/api/analyze",
        json={"project_path": "/tmp/test_project"}
    )
    assert response.status_code == 200
    assert "analysis_id" in response.json()
```

---

## Maintenance & Extensibility

### Adding a New Tool (e.g., Flawfinder)

**Step 1: Add parser**
```python
# backend/core/parsers/flawfinder_parser.py
def parse_flawfinder_csv(csv_output: str) -> List[Issue]:
    # Parse CSV → Issue objects
    pass
```

**Step 2: Add to orchestrator**
```python
# backend/core/analyzer.py
async def analyze_project(self, tools):
    if "flawfinder" in tools:
        issues += await self.run_flawfinder(...)
```

**Step 3: Update API/UI**
- Add "flawfinder" to tools list in API responses
- Add checkbox in UI to enable/disable

### Code Metrics & Complexity

- **Average function**: <50 lines
- **Max function**: <150 lines
- **No classes needed** (functional design preferred)
- **Cyclomatic complexity**: <10 per function

---

## Security Considerations

### Input Validation
- Validate project paths (no `..` traversal)
- Sanitize tool output before display
- Use Pydantic for API request validation

### File Access
- Run analysis within sandbox (don't access system files)
- Read-only access to source code
- No shell injection (use subprocess with list args, not shell=True)

### Data Privacy
- Store results locally only
- No external API calls
- No telemetry/logging of user code

---

## Failure Modes & Graceful Degradation

| Failure | Recovery |
|---------|----------|
| Tool not installed | Skip it, show message in UI |
| Tool timeout | Cancel job, mark results as incomplete |
| Parse failure | Log raw output, show "unparseable" in UI |
| Disk full | Graceful error, suggest cleanup |
| SQLite locked | Queue request, retry logic in backend |

---

## Summary: Why This Stack

✅ **Lightweight**: React + FastAPI = ~200MB RAM at idle
✅ **Fast**: Vite HMR for development, Uvicorn for fast execution
✅ **Simple**: Minimal dependencies, clear folder structure
✅ **Maintainable**: Python + JavaScript (both popular), straightforward code
✅ **Extensible**: Easy to add new tools, new UI views
✅ **Reliable**: SQLite for persistence, Pydantic for validation
✅ **No vendor lock-in**: All tools are open-source, can migrate anytime

---

## Recommended Reading & Resources

**Frontend:**
- React hooks: https://react.dev/reference/react
- Vite guide: https://vitejs.dev/guide/
- Recharts: https://recharts.org/api

**Backend:**
- FastAPI docs: https://fastapi.tiangolo.com/
- Uvicorn: https://www.uvicorn.org/
- Pydantic: https://docs.pydantic.dev/

**Database:**
- SQLite: https://www.sqlite.org/lang.html
- SQLAlchemy (optional ORM): https://docs.sqlalchemy.org/

**Tools:**
- GCC warnings: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html
- Cppcheck: http://cppcheck.sourceforge.net/
- Clang: https://clang-analyzer.llvm.org/
