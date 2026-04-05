import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  Cell,
  Tooltip,
  XAxis,
  YAxis,
  ResponsiveContainer,
} from "recharts";
import {
  exportAnalysisUrl,
  getAnalysis,
  getFileIssues,
  getHistory,
  health,
  startAnalysis,
} from "./services/api.js";
import "./App.css";

const SEVERITY_COLORS = {
  error: "#f87171",
  warning: "#fbbf24",
  style: "#60a5fa",
  info: "#94a3b8",
  note: "#a78bfa",
};

const CHART_COLORS = ["#60a5fa", "#34d399", "#fbbf24", "#f87171", "#a78bfa"];

const TOOL_ORDER = [
  "gcc",
  "cppcheck",
  "clang",
  "flawfinder",
  "doxygen",
  "rats",
  "splint",
];

const TOOL_LABELS = {
  gcc: "GCC (-Wall -Wextra -Wpedantic)",
  cppcheck: "Cppcheck (XML)",
  clang: "Clang static analyzer",
  flawfinder: "Flawfinder (security)",
  doxygen: "Doxygen (doc warnings)",
  rats: "RATS",
  splint: "Splint",
};

const DEFAULT_ON = new Set(["gcc", "cppcheck", "clang"]);

export default function App() {
  const [server, setServer] = useState(null);
  const [path, setPath] = useState("");
  const [toolChoice, setToolChoice] = useState({});
  const [incremental, setIncremental] = useState(false);
  const [busy, setBusy] = useState(false);
  const [analysisId, setAnalysisId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [loadErr, setLoadErr] = useState(null);
  const [expandedFile, setExpandedFile] = useState(null);
  const [fileIssues, setFileIssues] = useState([]);
  const [fileIssuesErr, setFileIssuesErr] = useState(null);
  const [issueToolFilter, setIssueToolFilter] = useState("");
  const [history, setHistory] = useState([]);

  useEffect(() => {
    health()
      .then(setServer)
      .catch(() => setServer({ status: "error", tools_status: {} }));
    getHistory(30)
      .then(setHistory)
      .catch(() => setHistory([]));
  }, []);

  useEffect(() => {
    if (!server?.tools_status) return;
    setToolChoice((prev) => {
      if (Object.keys(prev).length > 0) return prev;
      const n = {};
      for (const k of Object.keys(server.tools_status)) {
        n[k] = Boolean(server.tools_status[k] && DEFAULT_ON.has(k));
      }
      return n;
    });
  }, [server]);

  useEffect(() => {
    if (!analysisId) return;
    let cancelled = false;

    async function poll() {
      while (!cancelled) {
        try {
          const d = await getAnalysis(analysisId);
          if (cancelled) return;
          setDetail(d);
          setLoadErr(null);
          if (d.status === "completed" || d.status === "failed") {
            getHistory(30).then((h) => !cancelled && setHistory(h));
            break;
          }
        } catch (e) {
          if (!cancelled) setLoadErr(e?.message || "Failed to load analysis");
          break;
        }
        await new Promise((r) => setTimeout(r, 600));
      }
    }
    poll();
    return () => {
      cancelled = true;
    };
  }, [analysisId]);

  const toolKeys = useMemo(() => {
    if (!server?.tools_status) return [];
    return TOOL_ORDER.filter((k) => k in server.tools_status);
  }, [server]);

  async function onAnalyze(e) {
    e.preventDefault();
    const tools = Object.entries(toolChoice)
      .filter(([, v]) => v)
      .map(([k]) => k);
    if (!tools.length) return;
    setBusy(true);
    setExpandedFile(null);
    setFileIssues([]);
    setIssueToolFilter("");
    setDetail(null);
    setLoadErr(null);
    setAnalysisId(null);
    try {
      const { analysis_id } = await startAnalysis(path.trim(), tools, incremental);
      setAnalysisId(analysis_id);
      const d = await getAnalysis(analysis_id);
      setDetail(d);
    } catch (e) {
      setLoadErr(
        e?.response?.data?.detail?.toString?.() || e.message || "Request failed"
      );
    } finally {
      setBusy(false);
    }
  }

  async function toggleFile(fileId) {
    if (expandedFile === fileId) {
      setExpandedFile(null);
      setFileIssues([]);
      setIssueToolFilter("");
      return;
    }
    setExpandedFile(fileId);
    setIssueToolFilter("");
    setFileIssuesErr(null);
    try {
      const issues = await getFileIssues(analysisId, fileId);
      setFileIssues(issues);
    } catch (e) {
      setFileIssuesErr(e?.message || "Failed to load issues");
      setFileIssues([]);
    }
  }

  async function refresh() {
    if (!analysisId) return;
    try {
      const d = await getAnalysis(analysisId);
      setDetail(d);
      setLoadErr(null);
    } catch (e) {
      setLoadErr(e?.message || "Failed to refresh");
    }
  }

  const severityData = detail?.by_severity
    ? Object.entries(detail.by_severity).map(([name, value]) => ({
        name,
        value,
      }))
    : [];

  const toolData = detail?.by_tool
    ? Object.entries(detail.by_tool).map(([name, value]) => ({
        name,
        value,
      }))
    : [];

  const historyChart = useMemo(() => {
    const h = [...history].reverse();
    return h.map((row, i) => ({
      ...row,
      idx: i,
      label:
        (row.timestamp && String(row.timestamp).slice(5, 16)) ||
        row.analysis_id.slice(0, 8),
      issues: row.total_issues ?? 0,
    }));
  }, [history]);

  const issueToolsInFile = useMemo(() => {
    const s = new Set((fileIssues || []).map((x) => x.tool));
    return [...s].sort();
  }, [fileIssues]);

  return (
    <div className="app">
      <header className="header">
        <h1>C Source Analyzer</h1>
        <p className="muted">
          Multi-tool static analysis for <code>.c</code> / <code>.h</code> trees.
          Phase 2–4: Clang, Flawfinder, Doxygen, RATS, Splint, incremental reuse,
          export, history.
        </p>
        {server && (
          <p className="tools-line">
            Backend: {server.status}
            {server.available_tools?.length
              ? ` · installed: ${server.available_tools.join(", ")}`
              : " · install gcc, cppcheck, clang, etc. on PATH"}
            {server.clang_command && (
              <span className="muted"> · clang: {server.clang_command}</span>
            )}
          </p>
        )}
      </header>

      {historyChart.length > 0 && (
        <section className="chart-block history-section">
          <h3>Recent runs (completed)</h3>
          <div className="history-chart-wrap">
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={historyChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="label" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                <YAxis stroke="#94a3b8" allowDecimals={false} />
                <Tooltip contentStyle={{ background: "#1e293b" }} />
                <Line
                  type="monotone"
                  dataKey="issues"
                  name="Issues"
                  stroke="#60a5fa"
                  strokeWidth={2}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      <form className="panel" onSubmit={onAnalyze}>
        <label className="label">Project path (absolute)</label>
        <input
          className="input"
          value={path}
          onChange={(e) => setPath(e.target.value)}
          placeholder="e.g. /home/you/.../examples/sample-c-project"
          required
        />
        <p className="hint muted">
          Sample: <code>examples/sample-c-project</code> (absolute path).
        </p>

        <div className="checks tools-grid">
          {toolKeys.map((key) => (
            <label
              key={key}
              className={server.tools_status[key] ? "" : "tool-unavailable"}
            >
              <input
                type="checkbox"
                checked={Boolean(toolChoice[key])}
                disabled={!server.tools_status[key]}
                onChange={(e) =>
                  setToolChoice((c) => ({ ...c, [key]: e.target.checked }))
                }
              />{" "}
              {TOOL_LABELS[key] || key}
              {!server.tools_status[key] && (
                <span className="muted"> (not installed)</span>
              )}
            </label>
          ))}
        </div>

        <label className="incremental-row">
          <input
            type="checkbox"
            checked={incremental}
            onChange={(e) => setIncremental(e.target.checked)}
          />{" "}
          Incremental — reuse prior results for unchanged files (needs a
          previous completed run for this project)
        </label>

        <button className="btn" type="submit" disabled={busy}>
          {busy ? "Starting…" : "Analyze"}
        </button>
      </form>

      {loadErr && <p className="error">{loadErr}</p>}

      {detail && (
        <section className="results">
          <div className="status-bar">
            <span className={`badge status-${detail.status}`}>
              {detail.status}
            </span>
            {detail.duration_seconds != null && (
              <span className="muted">
                {" "}
                · {detail.duration_seconds.toFixed(2)}s
              </span>
            )}
          </div>

          {detail.status === "failed" &&
            (detail.total_issues == null || detail.total_issues === 0) && (
              <p className="error">
                Analysis failed (invalid path or internal error). Check backend
                logs.
              </p>
            )}

          <div className="cards">
            <div className="card">
              <div className="card-label">Issues</div>
              <div className="card-value">{detail.total_issues ?? "—"}</div>
            </div>
            <div className="card">
              <div className="card-label">Files</div>
              <div className="card-value">{detail.total_files ?? "—"}</div>
            </div>
          </div>

          {detail.status === "completed" && analysisId && (
            <div className="export-row">
              <span className="muted">Export:</span>
              <a
                className="link-btn"
                href={exportAnalysisUrl(analysisId, "csv")}
                download
              >
                CSV
              </a>
              <a
                className="link-btn"
                href={exportAnalysisUrl(analysisId, "json")}
                download
              >
                JSON
              </a>
            </div>
          )}

          {severityData.length > 0 && (
            <div className="chart-block">
              <h3>By severity</h3>
              <PieChart width={320} height={220}>
                <Pie
                  data={severityData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={72}
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {severityData.map((entry, i) => (
                    <Cell
                      key={entry.name}
                      fill={
                        SEVERITY_COLORS[entry.name] ||
                        CHART_COLORS[i % CHART_COLORS.length]
                      }
                    />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </div>
          )}

          {toolData.length > 0 && (
            <div className="chart-block">
              <h3>By tool</h3>
              <BarChart width={420} height={240} data={toolData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" allowDecimals={false} />
                <Tooltip contentStyle={{ background: "#1e293b" }} />
                <Legend />
                <Bar dataKey="value" name="Issues" fill="#60a5fa" />
              </BarChart>
            </div>
          )}

          <h3>Files</h3>
          <ul className="file-list">
            {(detail.files || []).map((f) => (
              <li key={f.file_id} className="file-item">
                <button
                  type="button"
                  className="file-row"
                  onClick={() => toggleFile(f.file_id)}
                >
                  <span className="file-path">{f.file_path}</span>
                  <span className="file-count">{f.issue_count}</span>
                </button>
                {expandedFile === f.file_id && (
                  <div className="issues-panel">
                    {issueToolsInFile.length > 1 && (
                      <div className="filter-row">
                        <label className="muted small-label">Tool filter</label>
                        <select
                          className="select"
                          value={issueToolFilter}
                          onChange={(e) => setIssueToolFilter(e.target.value)}
                        >
                          <option value="">All</option>
                          {issueToolsInFile.map((t) => (
                            <option key={t} value={t}>
                              {t}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                    {fileIssuesErr && (
                      <p className="error">{fileIssuesErr}</p>
                    )}
                    {!fileIssuesErr &&
                      fileIssues.filter(
                        (iss) =>
                          !issueToolFilter || iss.tool === issueToolFilter
                      ).length === 0 && (
                        <p className="muted">No issues for this file.</p>
                      )}
                    <table className="issue-table">
                      <thead>
                        <tr>
                          <th>Line</th>
                          <th>Tool</th>
                          <th>Severity</th>
                          <th>Message</th>
                        </tr>
                      </thead>
                      <tbody>
                        {fileIssues
                          .filter(
                            (iss) =>
                              !issueToolFilter || iss.tool === issueToolFilter
                          )
                          .map((iss, i) => (
                            <tr key={i}>
                              <td>{iss.line}</td>
                              <td>{iss.tool}</td>
                              <td>{iss.severity}</td>
                              <td>{iss.message}</td>
                            </tr>
                          ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </li>
            ))}
          </ul>

          {detail.status !== "completed" && detail.status !== "failed" && (
            <p className="muted">Running analysis…</p>
          )}

          {analysisId && (
            <button type="button" className="btn secondary" onClick={refresh}>
              Refresh
            </button>
          )}
        </section>
      )}
    </div>
  );
}
