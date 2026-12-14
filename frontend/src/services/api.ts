import type { AIModelInfo, JobStatus, ProjectItem, SystemInfo } from "../types/teddy";

const API_BASE = "http://127.0.0.1:8420/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail));
  }
  return res.json();
}

export const api = {
  health: () => req<{ status: string; ollama_running: boolean; blender_installed: boolean; blender_version: string | null }>("/health"),
  systemInfo: () => req<SystemInfo>("/system/info"),
  models: () => req<{ ollama_running: boolean; error: string | null; active_llm: string; active_vision: string; fallback_llm: string; models: AIModelInfo[] }>("/ai/models"),
  selectModel: (model_name: string, role: string) =>
    req("/ai/models/select", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ model_name, role }) }),
  testModel: (model_name?: string) =>
    req<{ ok: boolean; model: string; reply: string }>("/ai/test", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ model_name }) }),
  listProjects: () => req<ProjectItem[]>("/projects"),
  getProject: (id: string) => req<ProjectItem>(`/projects/${id}`),
  createProject: (payload: { name: string; mode: string; style: string; detail_level: string; prompt: string }) =>
    req<ProjectItem>("/projects", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  deleteProject: (id: string) => req(`/projects/${id}`, { method: "DELETE" }),
  uploadReference: async (projectId: string, file: File, viewAngle = "front") => {
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`${API_BASE}/projects/${projectId}/references?view_angle=${encodeURIComponent(viewAngle)}`, {
      method: "POST",
      body: fd,
    });
    if (!res.ok) throw new Error("Failed to upload reference image");
    return res.json();
  },
  startGeneration: (payload: {
    project_id: string;
    prompt: string;
    mode: string;
    style: string;
    detail_level: string;
    visible_blender: boolean;
    human_desktop: boolean;
    reference_accurate: boolean;
  }) =>
    req<{ job_id: string; status: string }>("/creation/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }),
  getJob: (jobId: string) => req<JobStatus>(`/jobs/${jobId}`),
  getJobState: (jobId: string) =>
    req<{ stage?: string; tool?: string; object?: string; completed_operations?: string[]; next_operation?: string; paused?: boolean; latest_screenshot?: string }>(`/jobs/${jobId}/state`),
  getJobLogs: (jobId: string) => req<{ job_id: string; logs: string[] }>(`/jobs/${jobId}/logs`),
  cancelJob: (jobId: string) => req(`/jobs/${jobId}/cancel`, { method: "POST" }),
  pauseJob: (jobId: string) => req(`/jobs/${jobId}/pause`, { method: "POST" }),
  resumeJob: (jobId: string) => req(`/jobs/${jobId}/resume`, { method: "POST" }),
  stopJob: (jobId: string) => req(`/jobs/${jobId}/stop`, { method: "POST" }),
  detectBlender: (custom_path?: string) =>
    req<{ installed: boolean; path: string | null; version: string | null }>("/blender/detect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ custom_path }),
    }),
  openInBlender: (project_id: string) =>
    req("/blender/open", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project_id }) }),
  trainingStatus: () => req<{ approved_examples: number; qlora_capable: boolean; vram_mb: number; note: string }>("/training/status"),
  assetUrl: (assetId: string) => `${API_BASE}/assets/${assetId}/file`,
  jobStreamUrl: (jobId: string) => `${API_BASE}/jobs/${jobId}/stream`,
};
