export type NavTab = "create" | "projects" | "models" | "settings";

export interface SystemInfo {
  os: string;
  architecture: string;
  cpu: string;
  threads: number;
  ram: { total_gb: number; available_gb: number; percent_used: number };
  disk: { total_gb: number; free_gb: number };
  gpu: { available: boolean; name: string; vram_total_mb: number; vram_free_mb: number; driver_version?: string };
  software: {
    python: string;
    node: string | null;
    git: string | null;
    ollama: string | null;
    rustc: string | null;
    blender: { installed: boolean; path: string | null; version: string | null; compatible: boolean };
  };
}

export interface AIModelInfo {
  name: string;
  type: string;
  quantization: string;
  estimated_size_gb: number;
  actual_size_gb: number;
  vision_supported: boolean;
  installed: boolean;
  is_active: boolean;
  is_vision_active: boolean;
  is_fallback: boolean;
  notes: string;
  hardware_fit: {
    fits_disk: boolean;
    fits_ram: boolean;
    fits_vram: boolean;
    allowed: boolean;
    warnings: string[];
  };
}

export interface ProjectItem {
  id: string;
  name: string;
  mode: string;
  style: string;
  detail_level: string;
  prompt: string;
  status: string;
  blend_file?: string | null;
  preview_image?: string | null;
  workspace_path: string;
  assets?: { id: string; type: string; file_path: string; size_bytes: number }[];
}

export interface JobStatus {
  id: string;
  project_id: string;
  status: string;
  current_operation: string;
  error?: {
    code: string;
    title: string;
    explanation: string;
    likely_cause: string;
    suggested_fix: string;
    retryable: boolean;
    raw_error?: string;
  } | null;
}
