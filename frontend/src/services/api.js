import axios from "axios";

const client = axios.create({
  baseURL: "/api",
  timeout: 600000,
});

export async function health() {
  const { data } = await client.get("/health");
  return data;
}

export async function startAnalysis(projectPath, tools, incremental = false) {
  const { data } = await client.post("/analyze", {
    project_path: projectPath,
    tools,
    incremental,
  });
  return data;
}

export async function getAnalysis(analysisId) {
  const { data } = await client.get(`/analysis/${analysisId}`);
  return data;
}

export async function getFileIssues(analysisId, fileId, toolFilter) {
  const params = {};
  if (toolFilter) params.tool = toolFilter;
  const { data } = await client.get(
    `/analysis/${analysisId}/files/${fileId}/issues`,
    { params }
  );
  return data;
}

export async function getHistory(limit = 40) {
  const { data } = await client.get("/history", { params: { limit } });
  return data;
}

export function exportAnalysisUrl(analysisId, format = "csv") {
  return `/api/analysis/${analysisId}/export?format=${format}`;
}
