# C Source Code Analyzer - Quick Start Guide

## Project Files Overview

You now have **3 comprehensive documents**:

### 1. **prompt.md** — What to Build
This document defines:
- **Project objectives** — what the analyzer should accomplish
- **Feature requirements** — specific capabilities and UI views
- **Data models** — SQLite schema for storing results
- **Integration scope** — which tools to integrate (GCC, Cppcheck, Clang, etc.)
- **Implementation details** — how to parse tool outputs and store results
- **Success criteria** — measurable goals for the MVP

**Use this when:** You're unsure what feature to build next, or need to explain the project to someone else.

---

### 2. **agent.md** — How to Build It
This document specifies:
- **Framework selection** — React + Vite (frontend), FastAPI (backend), SQLite (database)
- **Why each choice** — tradeoffs and alternatives considered
- **Architecture overview** — how components interact
- **Dependency lists** — exact packages to install (minimal list)
- **API design** — REST endpoints and JSON schemas
- **Performance targets** — memory usage, analysis speed, dashboard response times
- **Deployment strategy** — dev vs production setup

**Use this when:** You're implementing a feature and need to know which framework/tool to use.

---

### 3. **PROJECT_STRUCTURE.md** — Where Things Go
This document shows:
- **Complete directory tree** — every file and its purpose
- **File responsibilities** — what each source file handles
- **Size estimates** — disk/memory usage for each component
- **Development workflow** — how to add features day-to-day
- **Testing strategy** — unit, integration, manual test approaches
- **Common issues** — troubleshooting guide

**Use this when:** You're setting up the project or need to find where something lives.

---

## Quick Start: Setup in 5 Minutes

### Prerequisites
```bash
# Ensure these are installed on your WSL
gcc --version          # Should print gcc version
python3 --version      # Should print Python 3.x
node --version         # Should print Node.js version

# If not installed, run:
sudo apt update
sudo apt install -y build-essential python3 python3-venv python3-pip nodejs npm
```

### Initialize Backend

```bash
mkdir c-source-analyzer
cd c-source-analyzer

# Create backend directory and virtual environment
mkdir backend
cd backend
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install fastapi uvicorn pydantic

# Create main.py (minimal)
cat > main.py << 'EOF'
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI(title="C Source Analyzer")

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.get("/")
async def root():
    return FileResponse("static/index.html")

app.mount("/", StaticFiles(directory="static"), name="static")
EOF

# Run to verify
uvicorn main:app --reload
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

### Initialize Frontend

```bash
# New terminal, back in c-source-analyzer
npm create vite@latest frontend -- --template react
cd frontend
npm install

# Start dev server
npm run dev
```

**Expected output:**
```
  ➜  Local:   http://localhost:5173/
```

### Verify Setup

Open **http://localhost:5173** in your browser. You should see the Vite React starter page.

---

## What to Build First (MVP - 2 Week Timeline)

### Week 1: Backend Foundation + GCC Integration

**Day 1-2: Project Structure**
- [ ] Create `backend/core/analyzer.py` with file discovery
- [ ] Create `backend/core/tools.py` for subprocess execution
- [ ] Create `backend/database.py` with SQLite schema
- [ ] Create `backend/routes/analysis.py` with API endpoints

**Day 3-4: GCC Parser**
- [ ] Create `backend/core/parsers/gcc_parser.py`
- [ ] Parse GCC stderr output (regex-based)
- [ ] Store results in SQLite
- [ ] Test with a sample C file

**Day 5: API Endpoints**
- [ ] `POST /api/analyze` — start analysis
- [ ] `GET /api/analysis/{id}` — get results
- [ ] `GET /api/summary` — overall dashboard data

### Week 2: Frontend + Cppcheck Integration

**Day 1-2: Frontend Structure**
- [ ] Create `frontend/src/components/Dashboard.jsx`
- [ ] Create `frontend/src/components/FileList.jsx`
- [ ] Set up API client (`frontend/src/services/api.js`)
- [ ] Basic routing with React Router

**Day 3: Charts & Visualization**
- [ ] Install Recharts
- [ ] Create pie chart for severity distribution
- [ ] Create bar chart for issues by tool

**Day 4: Cppcheck Integration**
- [ ] Create `backend/core/parsers/cppcheck_parser.py`
- [ ] Parse Cppcheck XML output
- [ ] Add to analyzer orchestrator

**Day 5: Polish**
- [ ] Connect frontend to real API
- [ ] Fix loading states
- [ ] Test end-to-end

---

## Understanding the Data Flow

### Flow Diagram (Text Version)

```
User clicks "Analyze" in UI
    ↓
[React] POST /api/analyze { project_path: "/home/user/myproject" }
    ↓
[FastAPI] Receives request, creates analysis_id
    ↓
[Python] Spawns async task:
  1. Discover files: find *.c, *.h in project
  2. For each file:
     - Run: gcc -Wall -c file.c
     - Parse stderr → Issue objects
     - Run: cppcheck --xml file.c
     - Parse XML → Issue objects
  3. Insert all issues into SQLite
  4. Mark analysis as "completed"
    ↓
[React] Polls GET /api/analysis/{id}
    ↓
[FastAPI] Queries SQLite, returns:
  {
    "status": "completed",
    "total_issues": 234,
    "by_severity": { "error": 12, "warning": 145, "style": 77 },
    "files": [...]
  }
    ↓
[React] Renders Dashboard:
  - Cards showing totals
  - Pie chart: issues by severity
  - Bar chart: issues by tool
  - Table: files with issue counts
```

---

## Key Design Decisions (Why This Stack?)

### React + Vite (Frontend)
- ✅ Fast reload during development (HMR)
- ✅ Small bundle size (2-3MB gzipped)
- ✅ Rich chart library ecosystem (Recharts)
- ❌ Larger than plain HTML, but worth it for interactivity

### FastAPI (Backend)
- ✅ Modern async/await (handles concurrent requests)
- ✅ Built-in Pydantic validation (automatic schema validation)
- ✅ Lightweight (~100MB installed, 80-120MB at runtime)
- ❌ Requires Python, but we need it anyway for parsing

### SQLite (Database)
- ✅ Single file, zero setup
- ✅ ACID transactions (safe)
- ✅ Built-in to Python
- ❌ Not for high-concurrency (but we're single-user)

### System Tools (GCC, Cppcheck, etc.)
- ✅ No reimplementation of C compilation logic
- ✅ Up-to-date with system versions
- ✅ Used by every C developer
- ❌ Requires separate installation (documented in prompt.md)

---

## Typical Issues & Solutions

### Issue: "My changes in React aren't showing up"
**Solution:** Make sure Vite dev server is running:
```bash
cd frontend
npm run dev
```
Check browser console for errors (F12 → Console).

---

### Issue: "Backend API not responding"
**Solution:** Verify FastAPI is running:
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload
```
Verify port 8000 is listening:
```bash
lsof -i :8000
```

---

### Issue: "SQLite database locked"
**Solution:** Only one process should write at a time. If stuck:
```bash
# Kill any hanging Python processes
killall python3

# Or delete the lock file (careful!)
rm data/analysis.db-wal data/analysis.db-shm
```

---

### Issue: "GCC parser not working"
**Solution:** Verify GCC is installed and output format:
```bash
# Check GCC works
gcc -Wall -Wextra test.c 2>&1

# Look at actual output format
# Your regex in gcc_parser.py must match it exactly
```

---

## Next Steps After MVP

### Phase 2: Polish (Weeks 3-4)
- [ ] Add Clang static analyzer support
- [ ] Add Doxygen warning integration
- [ ] Historical tracking (trend charts)
- [ ] Incremental analysis (only changed files)

### Phase 3: Advanced Features (Weeks 5-6)
- [ ] Issue deduplication (same issue from multiple tools)
- [ ] Fix suggestions/quick fixes
- [ ] Export to CSV/JSON
- [ ] Security scanner integration (Flawfinder)

### Phase 4: Optimization (Week 7+)
- [ ] Performance profiling
- [ ] Database query optimization
- [ ] Caching strategies
- [ ] Parallel analysis across CPU cores

---

## Resources & Documentation Links

**In This Project:**
- `prompt.md` — Full requirements
- `agent.md` — Technical decisions
- `PROJECT_STRUCTURE.md` — Directory layout

**External:**
- React docs: https://react.dev
- FastAPI docs: https://fastapi.tiangolo.com
- Vite docs: https://vitejs.dev
- SQLite docs: https://sqlite.org
- GCC warnings: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html
- Cppcheck: http://cppcheck.sourceforge.net

---

## Command Reference

### Backend Commands
```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Linux/WSL
# or
venv\Scripts\activate     # Windows

# Install packages
pip install -r requirements.txt

# Run dev server
uvicorn main:app --reload --port 8000

# Run tests
pytest backend/tests/

# Deactivate venv
deactivate
```

### Frontend Commands
```bash
# Install packages
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Run tests
npm run test

# Preview production build
npm run preview
```

### Database Commands
```bash
# Open SQLite CLI
sqlite3 data/analysis.db

# View schema
sqlite> .schema

# Run a query
sqlite> SELECT * FROM issues LIMIT 10;

# Exit
sqlite> .exit
```

---

## Success Indicators (How You'll Know It's Working)

✅ **Level 1 (Basic):**
- Backend starts without errors
- Frontend displays Vite home page
- API `/health` endpoint responds with `{"status": "ok"}`

✅ **Level 2 (Functional):**
- Can click "Analyze" button on frontend
- Analysis runs on a test C file
- Results appear in dashboard after 5-10 seconds
- Issue count and severity distribution are correct

✅ **Level 3 (Complete MVP):**
- Multiple C files analyzed in sequence
- Can drill into individual file to see specific issues
- Filter by tool (GCC vs Cppcheck)
- Export results to CSV
- Idle memory usage <250MB

✅ **Level 4 (Production Ready):**
- Analyze realistic projects (100+ files) in <30 seconds
- Historical tracking shows trends
- Added at least one additional tool (Clang or Doxygen)
- Code is documented and tested
- Can hand off to another developer

---

## Maintenance: Adding a New Tool

Let's say you want to add Flawfinder (security-focused static analyzer):

### Step 1: Create Parser (20 lines)
```python
# backend/core/parsers/flawfinder_parser.py
import csv
from io import StringIO

def parse_flawfinder_csv(output: str) -> List[Issue]:
    """Parse Flawfinder CSV output."""
    reader = csv.DictReader(StringIO(output))
    issues = []
    for row in reader:
        issue = Issue(
            file=row['File'],
            line=int(row['Line']),
            tool='flawfinder',
            severity='warning',  # Flawfinder uses risk level
            category='security',
            message=row['Function_Name'] + ': ' + row['Issue']
        )
        issues.append(issue)
    return issues
```

### Step 2: Register in Analyzer (5 lines)
```python
# backend/core/analyzer.py
if "flawfinder" in self.enabled_tools:
    for file in self.files:
        result = subprocess.run(
            ["flawfinder", file.path],
            capture_output=True, text=True
        )
        issues += parse_flawfinder_csv(result.stdout)
```

### Step 3: Update API Response
No change needed! The API already returns tool name with each issue.

### Step 4: Test
```bash
flawfinder --version  # Verify it's installed
pytest backend/tests/test_parsers.py::test_flawfinder
```

**Done!** The tool now appears in all dashboards and reports.

---

## Final Checklist Before Starting

- [ ] WSL installed and updated
- [ ] GCC, Python, Node.js installed (`gcc --version`, etc.)
- [ ] Read `prompt.md` to understand requirements
- [ ] Reviewed `agent.md` for technical decisions
- [ ] Checked `PROJECT_STRUCTURE.md` for directory layout
- [ ] Created project directory and ran Quick Start setup
- [ ] Both backend and frontend servers start without errors
- [ ] Browser can access `http://localhost:5173`

---

**You're ready to build!** Start with Week 1 tasks above. Good luck! 🚀

