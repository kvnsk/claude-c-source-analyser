# C Source Code Analyzer - Project Structure

```
c-source-analyzer/
│
├── README.md                          # Project overview, quick start
├── LICENSE                            # MIT or similar
├── .gitignore                         # Git ignore rules
├── prompt.md                          # Project requirements (what to build)
├── agent.md                           # Technical architecture (how to build)
│
├── analyzer-config.json               # User config: tools, flags, paths
│
│
├── ┌─ FRONTEND (React + Vite) ──────────────────────────────────────┐
│   │                                                                  │
│   └─ frontend/
│       │
│       ├── package.json               # npm dependencies (18 packages max)
│       ├── vite.config.js             # Vite configuration
│       ├── index.html                 # HTML entry point
│       │
│       ├── src/
│       │   ├── main.jsx               # React app bootstrap
│       │   ├── App.jsx                # Root component, routing
│       │   ├── App.css                # Global styles
│       │   │
│       │   ├── pages/
│       │   │   ├── Home.jsx           # Landing page / recent analyses
│       │   │   ├── Analysis.jsx       # Results view for an analysis
│       │   │   ├── FileDetail.jsx     # Detailed view for one file's issues
│       │   │   └── NotFound.jsx       # 404 page
│       │   │
│       │   ├── components/
│       │   │   ├── Dashboard.jsx      # Cards: total issues, by severity, by tool
│       │   │   ├── FileList.jsx       # Sortable/filterable file table
│       │   │   ├── IssueTable.jsx     # Reusable issues table (line, col, tool, msg)
│       │   │   ├── Sidebar.jsx        # Navigation sidebar
│       │   │   ├── Header.jsx         # Top navigation bar
│       │   │   ├── LoadingSpinner.jsx # Loading indicator
│       │   │   ├── EmptyState.jsx     # Empty state placeholder
│       │   │   │
│       │   │   ├── Charts/
│       │   │   │   ├── SeverityPie.jsx    # Pie chart: issues by severity
│       │   │   │   ├── ToolBar.jsx       # Bar chart: issues by tool
│       │   │   │   ├── Timeline.jsx      # Line chart: issues over time (trends)
│       │   │   │   └── ComplexityDist.jsx # Histogram: complexity distribution
│       │   │   │
│       │   │   └── Common/
│       │   │       ├── Card.jsx       # Reusable card container
│       │   │       ├── Button.jsx     # Reusable button component
│       │   │       ├── Badge.jsx      # Status/severity badges
│       │   │       └── SearchBar.jsx  # Search/filter input
│       │   │
│       │   ├── hooks/
│       │   │   ├── useAnalysis.js     # Fetch analysis results, handle loading/error
│       │   │   ├── useFileList.js     # Fetch file list with pagination
│       │   │   └── useLocalStorage.js # Persist settings in browser storage
│       │   │
│       │   ├── services/
│       │   │   └── api.js             # Axios client: wraps all API calls
│       │   │
│       │   └── styles/
│       │       ├── variables.css      # CSS variables: colors, fonts, spacing
│       │       ├── layout.css         # Grid, flexbox layouts
│       │       └── responsive.css     # Media queries for mobile
│       │
│       ├── public/
│       │   └── favicon.ico            # Browser tab icon
│       │
│       └── dist/                      # Build output (gitignored)
│           ├── index.html
│           ├── assets/
│           │   ├── main.js (minified)
│           │   └── style.css (minified)
│           └── ... (gzipped, ~2-3MB)
│
│
├── ┌─ BACKEND (Python FastAPI) ────────────────────────────────────┐
│   │                                                                  │
│   └─ backend/
│       │
│       ├── requirements.txt           # Python dependencies (8 packages)
│       ├── main.py                    # FastAPI app entry point (80 lines)
│       ├── config.py                  # Load analyzer-config.json, environment
│       ├── database.py                # SQLite connection, schema creation
│       │
│       ├── routes/
│       │   ├── __init__.py
│       │   ├── analysis.py            # POST/GET /api/analyze*, /api/analyses
│       │   ├── files.py               # GET /api/files, /api/files/{id}/issues
│       │   └── system.py              # GET /api/health, /api/available-tools
│       │
│       ├── core/
│       │   ├── analyzer.py            # Main orchestrator class
│       │   │   - discover_files()
│       │   │   - run_analysis()
│       │   │   - parallel execution of tools
│       │   │   - store results to DB
│       │   │
│       │   ├── tools.py               # Tool execution & detection
│       │   │   - run_command()
│       │   │   - check_tool_available()
│       │   │   - timeout handling
│       │   │
│       │   └── parsers/
│       │       ├── __init__.py
│       │       ├── base.py            # Base parser class
│       │       ├── gcc_parser.py      # Parse GCC stderr
│       │       │   - Pattern: "file.c:10:5: warning: message"
│       │       │   - Return: List[Issue]
│       │       ├── cppcheck_parser.py # Parse Cppcheck XML output
│       │       │   - XML parsing
│       │       │   - Extract file, line, message, severity
│       │       ├── clang_parser.py    # Parse Clang static analyzer JSON
│       │       │   - JSON parsing (or text if --plist not available)
│       │       ├── doxygen_parser.py  # Parse Doxygen warnings (optional)
│       │       └── flawfinder_parser.py # Parse Flawfinder CSV (optional)
│       │
│       ├── models/
│       │   ├── schemas.py             # Pydantic models (API request/response)
│       │   │   - AnalysisRequest
│       │   │   - AnalysisResponse
│       │   │   - IssueData
│       │   │   - SummaryData
│       │   │   - FileInfo
│       │   │
│       │   └── database.py            # SQLAlchemy models (optional, can use raw SQL)
│       │       - AnalysisRun
│       │       - File
│       │       - Issue
│       │
│       ├── services/
│       │   ├── __init__.py
│       │   ├── analysis_service.py    # Business logic for analysis
│       │   ├── file_service.py        # File operations, filtering
│       │   └── cache_service.py       # Caching & incremental analysis
│       │
│       ├── utils/
│       │   ├── __init__.py
│       │   ├── logger.py              # Logging setup
│       │   ├── validators.py          # Input validation helpers
│       │   └── exceptions.py          # Custom exceptions
│       │
│       ├── static/                    # Frontend build output (symlinked from ../frontend/dist)
│       │   ├── index.html             # Served at /
│       │   └── assets/
│       │
│       ├── tests/                     # Unit tests
│       │   ├── __init__.py
│       │   ├── test_parsers.py        # Test GCC, Cppcheck parsers
│       │   ├── test_api.py            # Test API endpoints
│       │   ├── test_analyzer.py       # Test orchestration logic
│       │   └── fixtures/
│       │       ├── gcc_output.txt     # Sample GCC stderr
│       │       └── cppcheck_output.xml # Sample Cppcheck XML
│       │
│       └── venv/                      # Python virtualenv (gitignored)
│
│
├── ┌─ DATA & CONFIG ────────────────────────────────────────────────┐
│   │                                                                  │
│   └─ data/
│       ├── analysis.db                # SQLite database (gitignored)
│       ├── analysis_backup_*.db       # Auto-backups (optional)
│       └── config_template.json       # Template for analyzer-config.json
│
│
└── ┌─ DOCUMENTATION & CI ──────────────────────────────────────────┐
    │                                                                  │
    ├── .github/
    │   └── workflows/
    │       └── test.yml               # GitHub Actions: run tests on push
    │
    ├── docs/
    │   ├── INSTALLATION.md            # How to install tools, setup
    │   ├── USAGE.md                   # How to use the app
    │   ├── API.md                     # API endpoint documentation
    │   ├── ARCHITECTURE.md            # Deep dive on design decisions
    │   └── ADDING_TOOLS.md            # How to integrate new tools
    │
    └── examples/
        ├── sample-c-project/          # Small C project for testing
        │   ├── src/
        │   │   └── main.c
        │   └── Makefile
        │
        ├── analyzer-config.json.example # Example configuration
        └── screenshots/                # UI screenshots (optional)
```

---

## File Descriptions & Responsibilities

### Root Level

| File | Purpose | Size |
|------|---------|------|
| `prompt.md` | Project requirements & feature spec | 5KB |
| `agent.md` | Technical architecture & framework selection | 8KB |
| `analyzer-config.json` | User configuration (tools, paths, flags) | 0.5KB |
| `.gitignore` | Ignore: venv/, dist/, *.db, node_modules/ | 0.5KB |

### Backend Core Files

| File | Purpose | Lines | Responsibilities |
|------|---------|-------|------------------|
| `main.py` | FastAPI app initialization | 80 | Create app, register routes, static files, CORS |
| `config.py` | Load & validate configuration | 40 | Parse analyzer-config.json, env vars |
| `database.py` | SQLite setup & queries | 150 | Create tables, execute SQL, migrations |
| `analyzer.py` | Main orchestration | 200 | Discover files, run tools, parse, store |
| `tools.py` | Tool execution | 120 | subprocess calls, timeouts, error handling |

### Parsers (Backend)

| File | Purpose | Lines | Tool |
|------|---------|-------|------|
| `gcc_parser.py` | Regex-based stderr parsing | 60 | GCC |
| `cppcheck_parser.py` | XML parsing | 80 | Cppcheck |
| `clang_parser.py` | JSON parsing | 70 | Clang |
| `doxygen_parser.py` | Log file parsing | 50 | Doxygen |
| `flawfinder_parser.py` | CSV parsing | 50 | Flawfinder |

### Routes (Backend)

| File | Purpose | Lines | Endpoints |
|------|---------|-------|-----------|
| `analysis.py` | Analysis CRUD | 120 | POST /analyze, GET /analyses, GET /analysis/{id} |
| `files.py` | File listing & details | 100 | GET /files, GET /files/{id}/issues |
| `system.py` | Health & metadata | 40 | GET /health, GET /available-tools |

### Frontend Components

| File | Purpose | Type | Complexity |
|------|---------|------|-----------|
| `App.jsx` | Root component, routing | Container | Simple |
| `Dashboard.jsx` | Overview cards + charts | Container | Medium |
| `FileList.jsx` | File browser with sorting | Container | Medium |
| `FileDetail.jsx` | Issues for one file | Container | Simple |
| `IssueTable.jsx` | Reusable issue table | Presentational | Simple |
| `SeverityPie.jsx` | Pie chart (Recharts) | Presentational | Simple |
| `ToolBar.jsx` | Bar chart (Recharts) | Presentational | Simple |

---

## Directory Sizes (Estimates)

```
frontend/node_modules/     ~400MB (npm packages, includes all dependencies)
frontend/dist/              ~8-10MB (production build, gzipped ~2-3MB)
backend/venv/               ~150MB (Python packages)
backend/                    ~2MB (source code)
data/analysis.db            ~20MB (typical project database)

TOTAL UNCOMPRESSED:         ~580MB
TOTAL INSTALLED:            ~250MB (at runtime)
PRODUCTION DEPLOYMENT:      ~15MB (dist/ + backend source)
```

---

## Development Workflow (Day-to-Day)

### Start Development

```bash
# Terminal 1: Backend
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd frontend
npm run dev

# Terminal 3: Optional - Test tools
gcc --version
cppcheck --version

# Browser: http://localhost:5173
```

### Add New Feature (Example: Add Flawfinder Support)

**1. Create parser** (`backend/core/parsers/flawfinder_parser.py`)
```python
def parse_flawfinder_csv(csv_output: str) -> List[Issue]:
    # 20-30 lines of parsing logic
    pass
```

**2. Register in analyzer** (`backend/core/analyzer.py`)
```python
if "flawfinder" in enabled_tools:
    issues += await run_flawfinder(files)
```

**3. Update UI** (`frontend/src/services/api.js`)
```javascript
// No change needed - API already returns tool name with each issue
```

**4. Test**
```bash
pytest backend/tests/test_parsers.py::test_flawfinder
```

### Commit & Push

```bash
git add .
git commit -m "feat: add flawfinder integration"
git push origin main
```

---

## Performance Optimization Points

### Frontend
- **Code splitting**: Load charts only when needed
- **Lazy loading**: Defer file list rendering until scrolled into view
- **Memoization**: Wrap components with React.memo() if expensive renders
- **CSS**: Use `variables.css` for theming (avoid runtime style recalculation)

### Backend
- **Caching**: Skip re-analyzing unchanged files (compare mtime)
- **Parallel execution**: Run multiple tools concurrently (asyncio)
- **Database indexing**: Ensure queries use indexes (file_id, analysis_id)
- **Pagination**: Load file list in chunks, not all at once

### Database
```sql
-- Fast queries with these indexes:
CREATE INDEX idx_issues_analysis ON issues(analysis_id);
CREATE INDEX idx_issues_file ON issues(file_id);
CREATE INDEX idx_files_analysis ON files(analysis_id);
```

---

## Testing Strategy

### Unit Tests (40% of code)
- Parser functions: `test_gcc_parser.py`, `test_cppcheck_parser.py`
- Validator functions: `test_validators.py`
- React components: `__tests__/components/`

### Integration Tests (30% of code)
- API endpoints: `test_api.py`
- Full analysis flow: `test_analyzer.py`

### Manual Testing (30%)
- Run on sample C project
- Verify UI matches data
- Check performance on large projects

---

## Troubleshooting Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| `gcc: command not found` | Tool not installed | `sudo apt install gcc` |
| `CORS error` in browser | Backend CORS config | Check `main.py` CORS settings |
| `database locked` | SQLite write conflict | Add retry logic in `database.py` |
| `Out of memory` | Large analysis | Process files in batches |
| `Slow queries` | Missing indexes | Add indexes from `database.py` |

---

## Migration Path (For Future)

If this tool needs to scale beyond single-user:

1. **Multi-user support**: Add authentication (JWT tokens)
2. **Multiple projects**: Add project selection in UI
3. **Larger database**: Consider PostgreSQL instead of SQLite
4. **Distributed analysis**: Use job queue (Celery) for long-running tasks
5. **Cloud deployment**: Containerize (Dockerfile) for AWS/Azure/GCP

**But for now**: Single-user, local-only, keep it simple.

---

## Success Checklist

- ✅ Backend starts in <3 seconds
- ✅ Frontend builds in <5 seconds
- ✅ First analysis runs in <10 seconds
- ✅ Dashboard loads in <1 second
- ✅ Idle RAM usage <250MB
- ✅ SQLite DB <50MB for typical project
- ✅ All tests pass
- ✅ Code is understandable (no magic)
- ✅ Can add new tool in <30 minutes
- ✅ No external API calls (all local)

