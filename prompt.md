# C Source Code Analyzer - Project Prompt

## Project Overview

Build a **comprehensive static code analysis dashboard** for C source code that aggregates warnings, issues, and metrics from multiple open-source analysis tools into a single, visual web interface. This tool will help developers quickly identify code quality issues, security vulnerabilities, and style violations across their C codebases.

---

## Core Objectives

1. **Integrate Multiple Static Analysis Tools** — aggregate results from various linting and analysis tools into one unified dashboard
2. **Provide Visual Dashboard** — display analysis results with charts, metrics, and drill-down views
3. **Support Batch Analysis** — analyze entire projects/directories and cache results
4. **Enable Trend Tracking** — store historical analysis data to show progress over time
5. **Keep It Lightweight** — run efficiently on modest hardware (i5 dual-core, 8GB DDR3 RAM)
6. **Ensure Long-Term Maintainability** — simple, modular codebase with minimal external dependencies

---

## Static Analysis Tools to Integrate

### Primary Tools (Must-Have)

1. **GCC Warnings** (`gcc -Wall -Wextra -Wpedantic`)
   - Compile C code with strict warning flags
   - Extract and categorize warnings (unused variables, type mismatches, etc.)
   - Parse GCC output to structured format

2. **Cppcheck** (Standalone static analyzer)
   - Detect memory leaks, buffer overflows, uninitialized variables
   - Parse XML output (`--xml` flag)
   - Filter by severity (error, warning, style, portability, performance)

3. **Clang Static Analyzer** (Optional but recommended)
   - Data flow analysis, null pointer checks
   - Output in JSON or text format
   - Focus on deep semantic bugs

### Secondary Tools (Nice-to-Have)

4. **Doxygen** (Documentation + comment checker)
   - Validate documentation completeness
   - Flag missing or malformed doc comments
   - Parse Doxygen warnings output

5. **Flawfinder** (Security scanner)
   - Identify potential security issues in C code
   - Focus on dangerous functions (`strcpy`, `gets`, etc.)
   - Output in CSV or JSON

6. **RATS** (Rough Auditing Tool for Security)
   - Security-focused static analysis
   - Lightweight, good for quick scans

7. **Splint** (Annotation-based checker)
   - Lint-like tool with custom annotations
   - Detailed output on code defects

### Analysis Scope

- **Per-File Analysis** — warnings and metrics per source file
- **Per-Function Analysis** — cyclomatic complexity, function metrics (using custom parsing)
- **Project-Level Aggregation** — total issues, issue distribution, trends
- **Issue Categorization** — by type (style, performance, security, correctness, documentation)
- **Severity Levels** — error, warning, style, info

---

## Feature Requirements

### 1. Backend Analysis Engine

#### Core Responsibilities:
- **File Discovery** — recursively scan directory for `.c` and `.h` files
- **Tool Execution** — run each analyzer tool with appropriate flags
- **Output Parsing** — convert tool-specific output to unified JSON schema
- **Result Storage** — cache in SQLite for fast retrieval
- **Incremental Analysis** — only re-analyze changed files (optional but desirable)

#### API Endpoints:

```
POST /api/analyze
  - Request: { project_path: string, tools: string[] }
  - Response: { analysis_id: string, status: "queued" }
  - Behavior: Async analysis job, return immediately

GET /api/analysis/{id}
  - Response: { status, progress, results }

GET /api/project/summary
  - Response: { total_files, total_issues, by_severity, by_type, by_tool }

GET /api/files
  - Response: [ { file_path, issue_count, by_type, last_analyzed } ]

GET /api/file/{file_id}/issues
  - Response: [ { line, column, tool, severity, message, category } ]

GET /api/metrics
  - Response: { complexity_score, documentation_coverage, issue_density }

GET /api/history
  - Response: [ { timestamp, total_issues, by_severity } ]

DELETE /api/analysis/{id}
  - Clear cached analysis results
```

### 2. Frontend Dashboard

#### Main Views:

1. **Overview Dashboard** (Landing page)
   - Key metrics cards: Total Issues, Files Scanned, Issues per Tool
   - Pie chart: Issues by severity (error/warning/style/info)
   - Line chart: Issues over time (if historical data exists)
   - Bar chart: Issues by tool distribution

2. **Project Analysis View**
   - File browser/list with sortable columns: filename, issue count, last analyzed
   - Heatmap or color-coded list showing file risk level
   - Filter by tool, severity, category
   - Search/jump to file

3. **File Details View**
   - Code viewer with syntax highlighting (optional)
   - Issue table: line number, column, tool, severity, message
   - Tool-specific badge/icon for each issue
   - Drill-down: click issue to see context

4. **Tool Comparison View** (Optional)
   - Side-by-side comparison of tool output for same file
   - Identify duplicate/conflicting issues
   - Tool coverage matrix

5. **Analytics View** (Optional)
   - Cyclomatic complexity distribution
   - Issue density by file size
   - Tool effectiveness (issues per 100 LOC)
   - Historical trends (date range selector)

#### UI Components:
- Responsive grid layout for cards and charts
- Dark/light mode support
- Keyboard shortcuts for navigation
- Minimal loading states (skeleton screens)
- Export results as CSV/JSON

### 3. Data Model (SQLite Schema)

```sql
-- Core analysis run
CREATE TABLE analysis_runs (
  id TEXT PRIMARY KEY,
  project_path TEXT NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
  status TEXT,  -- queued, running, completed, failed
  total_files INT,
  total_issues INT
);

-- Files analyzed
CREATE TABLE files (
  id TEXT PRIMARY KEY,
  analysis_id TEXT,
  file_path TEXT UNIQUE,
  file_size INT,
  lines_of_code INT,
  last_analyzed DATETIME,
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id)
);

-- Issues found
CREATE TABLE issues (
  id TEXT PRIMARY KEY,
  analysis_id TEXT,
  file_id TEXT,
  tool TEXT,  -- gcc, cppcheck, clang, etc.
  severity TEXT,  -- error, warning, style, info
  category TEXT,  -- security, performance, correctness, style, documentation
  line INT,
  column INT,
  message TEXT,
  suggestion TEXT,  -- optional fix hint
  timestamp DATETIME,
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id),
  FOREIGN KEY(file_id) REFERENCES files(id)
);

-- Tool configurations
CREATE TABLE tool_configs (
  id TEXT PRIMARY KEY,
  tool_name TEXT UNIQUE,  -- gcc, cppcheck, etc.
  enabled BOOLEAN DEFAULT 1,
  flags TEXT,  -- custom flags for this tool
  timeout INT,  -- seconds
  enabled_checks TEXT  -- comma-separated if applicable
);

-- Historical metrics (for trending)
CREATE TABLE metrics_history (
  id TEXT PRIMARY KEY,
  analysis_id TEXT,
  timestamp DATETIME,
  total_issues INT,
  issues_by_severity TEXT,  -- JSON: { "error": 5, "warning": 20, ... }
  issues_by_type TEXT,  -- JSON
  issues_by_tool TEXT,  -- JSON
  FOREIGN KEY(analysis_id) REFERENCES analysis_runs(id)
);
```

### 4. Configuration & Customization

#### User Should Be Able To:
- Enable/disable specific tools (e.g., skip Doxygen if not needed)
- Set custom compiler flags for GCC analysis
- Configure tool-specific options (cppcheck enable/disable checks)
- Set project-wide filters (exclude paths, file patterns)
- Define custom severity mappings

#### Configuration File: `analyzer-config.json`
```json
{
  "project_name": "MyProject",
  "source_paths": ["src", "lib"],
  "exclude_patterns": ["build/*", "*.test.c"],
  "tools": {
    "gcc": {
      "enabled": true,
      "flags": "-Wall -Wextra -Wpedantic -std=c99",
      "timeout": 30
    },
    "cppcheck": {
      "enabled": true,
      "std": "c99",
      "enable": ["all", "missingInclude"],
      "timeout": 60
    },
    "clang": {
      "enabled": false
    },
    "doxygen": {
      "enabled": true,
      "check_documentation": true
    },
    "flawfinder": {
      "enabled": false
    }
  },
  "analysis": {
    "cache_results": true,
    "track_history": true,
    "save_history_every_n_runs": 5
  }
}
```

---

## Implementation Details

### 1. Tool Integration Strategy

#### For Each Tool:
1. **Check if installed** — `which gcc`, `which cppcheck`, etc.
2. **Run with output capture** — subprocess/shell execution with stderr → stdout redirection
3. **Parse output format** — regex-based or format-specific parsers for each tool
4. **Normalize to common schema** — convert each tool's format to unified JSON:
   ```json
   {
     "file": "src/main.c",
     "line": 42,
     "column": 10,
     "tool": "gcc",
     "severity": "warning",
     "category": "correctness",
     "message": "unused variable 'x'",
     "suggestion": null
   }
   ```
5. **Store results** — insert into SQLite

#### Tool-Specific Parsers:

- **GCC**: Parse stderr, extract with regex: `src/main.c:42:10: warning: unused variable 'x'`
- **Cppcheck**: Use `--xml` output, parse XML tree to JSON
- **Clang**: Parse JSON output directly or parse text output
- **Doxygen**: Parse warning log (generated in build)
- **Flawfinder**: Parse CSV output
- **RATS**: Parse XML output

### 2. Performance Considerations

- **Parallel tool execution** — run multiple tools concurrently (threading/async)
- **Caching layer** — cache results per file, invalidate only if file changed (check mtime)
- **Lazy evaluation** — fetch results on-demand from API, don't load all issues at startup
- **Database indexing** — index on (analysis_id, file_id, tool, severity) for fast queries

### 3. Error Handling

- **Missing tools** — gracefully skip unavailable tools, report to user
- **Parse failures** — log unparseable output, fallback to raw message
- **Timeout handling** — kill hung processes, mark as "incomplete"
- **File access errors** — skip unreadable files, log warnings

---

## Non-Functional Requirements

### Performance
- **Analysis time**: <5 seconds for small project (50 files), <30 seconds for large (500+ files)
- **Dashboard load**: <1 second to initial render, <200ms per interaction
- **Memory**: <250MB idle, <500MB during active analysis
- **Storage**: SQLite DB <50MB for typical project

### Reliability
- **No data loss** — atomic writes to database
- **Graceful degradation** — if one tool fails, continue with others
- **Resumable analysis** — if interrupted, can restart without data loss

### Usability
- **Intuitive navigation** — user can find issues without guidance
- **Quick feedback** — user sees progress during analysis
- **Export capability** — save results as CSV for reporting

### Maintainability
- **Code organization** — clear separation of concerns (analysis, parsing, storage, API, UI)
- **Testability** — unit tests for parsers, mock tool outputs
- **Documentation** — docstrings, inline comments for complex logic

---

## Development Workflow

### Phase 1: MVP (Week 1-2)
- [ ] Backend: FastAPI skeleton with basic file discovery
- [ ] Integrate one tool (GCC) with parser
- [ ] SQLite schema and basic CRUD
- [ ] Frontend: React app with overview and file list
- [ ] API: `/analyze`, `/project/summary`, `/files`

### Phase 2: Multi-Tool Support (Week 2-3)
- [ ] Add Cppcheck integration
- [ ] Add Clang static analyzer
- [ ] Tool comparison view
- [ ] Configuration file support

### Phase 3: Analytics & Polish (Week 3-4)
- [ ] Historical tracking and trending
- [ ] Advanced filtering and search
- [ ] Export to CSV/JSON
- [ ] Performance optimization

### Phase 4: Optional Enhancements (Later)
- [ ] Doxygen integration
- [ ] Security scanner (Flawfinder, RATS)
- [ ] Issue deduplication across tools
- [ ] Fix suggestions/auto-remediation hints

---

## Success Criteria

1. ✅ Dashboard displays analysis results from at least 3 tools
2. ✅ Can analyze a realistic C project (100+ files) in <30 seconds
3. ✅ Runs comfortably on i5 dual-core with 8GB RAM (leave >5GB free)
4. ✅ Code is maintainable by a solo developer (no framework magic, clear structure)
5. ✅ Results are persistent (survives app restart)
6. ✅ User can drill down from summary → files → issues → details

---

## Deployment Notes

- **Development**: Run both backend and frontend locally on WSL with `npm run dev` + `uvicorn main:app --reload`
- **Production**: Build React to static files, serve alongside FastAPI binary
- **Data persistence**: SQLite file stored in project directory or `~/.cache/c-analyzer/`
- **No external services** — all analysis runs locally, no cloud dependencies

---

## References & Tools

- **GCC warnings**: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html
- **Cppcheck**: http://cppcheck.sourceforge.net/
- **Clang Static Analyzer**: https://clang-analyzer.llvm.org/
- **Flawfinder**: https://dwheeler.com/flawfinder/
- **RATS**: https://www.fortifysoftware.com/rats/
- **Splint**: http://www.splint.org/

---

## Glossary

- **Analysis Run** — one execution of all enabled tools against a project
- **Issue** — a single warning/error found by a tool at a specific location
- **Severity** — error, warning, style, info (importance level)
- **Category** — correctness, security, performance, style, documentation (issue type)
- **Tool** — a static analyzer (gcc, cppcheck, clang, etc.)
- **Cyclomatic Complexity** — measure of code path complexity per function
- **LOC** — lines of code (excluding comments and blank lines)
