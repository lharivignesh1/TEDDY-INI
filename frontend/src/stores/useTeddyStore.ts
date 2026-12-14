import { create } from "zustand";
import { api } from "../services/api";
import type { AIModelInfo, JobStatus, NavTab, ProjectItem, SystemInfo } from "../types/teddy";

interface TeddyState {
  activeTab: NavTab;
  setActiveTab: (tab: NavTab) => void;
  backendOnline: boolean;
  ollamaRunning: boolean;
  blenderInstalled: boolean;
  blenderVersion: string | null;
  systemInfo: SystemInfo | null;
  models: AIModelInfo[];
  activeLlm: string;
  activeVision: string;
  projects: ProjectItem[];
  selectedProject: ProjectItem | null;
  activeJob: JobStatus | null;
  jobLogs: string[];
  refreshAll: () => Promise<void>;
  selectProject: (id: string) => Promise<void>;
  setActiveJob: (job: JobStatus | null) => void;
  appendLog: (line: string) => void;
  clearLogs: () => void;
}

export const useTeddyStore = create<TeddyState>((set) => ({
  activeTab: "create",
  setActiveTab: (tab) => set({ activeTab: tab }),
  backendOnline: false,
  ollamaRunning: false,
  blenderInstalled: false,
  blenderVersion: null,
  systemInfo: null,
  models: [],
  activeLlm: "teddy-creative:latest",
  activeVision: "teddy-creative:latest",
  projects: [],
  selectedProject: null,
  activeJob: null,
  jobLogs: [],

  refreshAll: async () => {
    try {
      const [h, sys, mdl, projs] = await Promise.all([
        api.health(),
        api.systemInfo(),
        api.models(),
        api.listProjects(),
      ]);
      set({
        backendOnline: h.status === "ok",
        ollamaRunning: h.ollama_running,
        blenderInstalled: h.blender_installed,
        blenderVersion: h.blender_version,
        systemInfo: sys,
        models: mdl.models,
        activeLlm: mdl.active_llm,
        activeVision: mdl.active_vision,
        projects: projs,
      });
    } catch {
      set({ backendOnline: false });
    }
  },

  selectProject: async (id: string) => {
    const detail = await api.getProject(id);
    set({ selectedProject: detail });
  },

  setActiveJob: (job) => set({ activeJob: job }),
  appendLog: (line) => set((s) => ({ jobLogs: [...s.jobLogs, line] })),
  clearLogs: () => set({ jobLogs: [] }),
}));
