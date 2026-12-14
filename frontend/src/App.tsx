import { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  Cpu,
  ExternalLink,
  ImagePlus,
  Loader2,
  Play,
  Square,
  Trash2,
  X,
} from "lucide-react";
import { Sidebar } from "./components/Sidebar";
import { Viewport3D } from "./components/Viewport3D";
import { api } from "./services/api";
import { useTeddyStore } from "./stores/useTeddyStore";

export function App() {
  const {
    activeTab,
    systemInfo,
    models,
    activeLlm,
    projects,
    selectedProject,
    activeJob,
    jobLogs,
    refreshAll,
    selectProject,
    setActiveJob,
    appendLog,
    clearLogs,
  } = useTeddyStore();

  const [projectName, setProjectName] = useState("My_3D_Object");
  const [prompt, setPrompt] = useState("Create a realistic 3D model matching the uploaded reference image.");
  const [detailLevel, setDetailLevel] = useState<"basic" | "advanced" | "professional" | "ultra">("professional");
  const [visibleBlender, setVisibleBlender] = useState(true);
  const [refFiles, setRefFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [customBlenderPath, setCustomBlenderPath] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const previewUrls = useMemo(() => refFiles.map((f) => URL.createObjectURL(f)), [refFiles]);
  useEffect(() => {
    return () => previewUrls.forEach((u) => URL.revokeObjectURL(u));
  }, [previewUrls]);

  const handleGenerate = async () => {
    if (!prompt.trim() && refFiles.length === 0) return;
    setSubmitting(true);
    clearLogs();
    setStatusMsg(null);
    try {
      const proj = await api.createProject({
        name: projectName.trim() || "My_3D_Object",
        mode: "3d_object",
        style: "realistic",
        detail_level: detailLevel,
        prompt: prompt.trim() || "Reconstruct 3D object from reference image",
      });

      for (const file of refFiles) {
        await api.uploadReference(proj.id, file, "front");
      }

      const jobRes = await api.startGeneration({
        project_id: proj.id,
        prompt: prompt.trim() || "Reconstruct 3D object from reference image",
        mode: "3d_object",
        style: "realistic",
        detail_level: detailLevel,
        visible_blender: visibleBlender,
        human_desktop: false,
        reference_accurate: true,
      });

      setActiveJob({ id: jobRes.job_id, project_id: proj.id, status: jobRes.status, current_operation: "Queued" });

      const es = new EventSource(api.jobStreamUrl(jobRes.job_id));
      es.onmessage = async (ev) => {
        const data = JSON.parse(ev.data);
        if (data.keepalive) return;
        if (data.log) appendLog(data.log);
        const fullJob = await api.getJob(jobRes.job_id);
        setActiveJob(fullJob);
        if (["completed", "failed", "cancelled"].includes(data.status)) {
          es.close();
          await refreshAll();
          await selectProject(proj.id);
        }
      };
      es.onerror = () => es.close();
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  };

  const glbAsset = selectedProject?.assets?.find((a) => a.type === "glb");

  return (
    <div className="min-h-screen flex text-slate-100">
      <Sidebar />

      <main className="flex-1 p-6 overflow-y-auto space-y-6">
        {activeTab === "create" && (
          <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5 glass-panel rounded-2xl p-6 space-y-5">
              <div>
                <h2 className="text-xl font-bold text-white">3D Object Studio</h2>
                <p className="text-xs text-slate-400 mt-1">
                  Upload a reference image to reconstruct a textured 3D model and open it in Blender.
                </p>
              </div>

              <div>
                <label className="text-xs font-medium text-slate-300 block mb-1.5">Project Name</label>
                <input
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/90 border border-slate-700/80 px-3.5 py-2.5 text-sm focus:outline-none focus:border-amber-500"
                />
              </div>

              <div>
                <label className="text-xs font-medium text-slate-300 block mb-1.5">Reference Image</label>
                {previewUrls.length > 0 ? (
                  <div className="relative rounded-2xl overflow-hidden border border-slate-700 bg-slate-950 flex items-center justify-center p-2">
                    <img src={previewUrls[0]} alt="Reference" className="max-h-52 rounded-xl object-contain" />
                    <button
                      onClick={() => setRefFiles([])}
                      className="absolute top-2.5 right-2.5 p-1.5 rounded-lg bg-slate-900/90 text-slate-300 hover:text-rose-400 border border-slate-700"
                      title="Remove image"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                ) : (
                  <label className="flex flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-slate-700/80 bg-slate-900/40 p-8 cursor-pointer hover:border-amber-500/60 transition text-center">
                    <ImagePlus className="w-7 h-7 text-amber-400" />
                    <span className="text-sm font-medium text-slate-200">Drop or click to upload image</span>
                    <span className="text-xs text-slate-500">PNG, JPG, WEBP, AVIF supported</span>
                    <input
                      type="file"
                      accept="image/*"
                      className="hidden"
                      onChange={(e) => setRefFiles(Array.from(e.target.files ?? []))}
                    />
                  </label>
                )}
              </div>

              <div>
                <label className="text-xs font-medium text-slate-300 block mb-1.5">Object Description</label>
                <textarea
                  rows={3}
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  className="w-full rounded-xl bg-slate-900/90 border border-slate-700/80 px-3.5 py-2.5 text-sm focus:outline-none focus:border-amber-500"
                  placeholder="Describe the 3D object..."
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-medium text-slate-300 block mb-1.5">Detail Level</label>
                  <select
                    value={detailLevel}
                    onChange={(e) => setDetailLevel(e.target.value as "basic" | "advanced" | "professional" | "ultra")}
                    className="w-full rounded-xl bg-slate-900/90 border border-slate-700/80 px-3 py-2 text-xs text-slate-200"
                  >
                    <option value="basic">Basic</option>
                    <option value="advanced">Advanced</option>
                    <option value="professional">Professional</option>
                    <option value="ultra">Ultra</option>
                  </select>
                </div>
                <label className="flex items-center justify-between p-3 rounded-xl bg-slate-900/60 border border-slate-800 text-xs text-slate-300 cursor-pointer self-end">
                  <span>Open Blender</span>
                  <input
                    type="checkbox"
                    checked={visibleBlender}
                    onChange={(e) => setVisibleBlender(e.target.checked)}
                    className="rounded accent-amber-500"
                  />
                </label>
              </div>

              {statusMsg && (
                <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-300">{statusMsg}</div>
              )}

              <button
                onClick={handleGenerate}
                disabled={submitting}
                className="w-full py-3.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-400 hover:to-orange-400 text-slate-950 font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-amber-500/20 disabled:opacity-50 transition"
              >
                {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
                Create 3D Object
              </button>
            </div>

            <div className="lg:col-span-7 space-y-5">
              <Viewport3D
                glbUrl={glbAsset ? api.assetUrl(glbAsset.id) : null}
                canOpenBlender={Boolean(selectedProject?.blend_file)}
                onOpenBlender={() => selectedProject && api.openInBlender(selectedProject.id)}
              />
              {glbAsset && (
                <div className="flex justify-end">
                  <a
                    href={api.assetUrl(glbAsset.id)}
                    download={`${selectedProject?.name || "final_model"}.glb`}
                    className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-200"
                  >
                    Export GLB
                  </a>
                </div>
              )}

              <div className="glass-panel rounded-2xl p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <h3 className="font-semibold text-sm text-white">Generation Progress</h3>
                    {activeJob && (
                      <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
                        {activeJob.status}
                      </span>
                    )}
                  </div>
                  {activeJob && !["completed", "failed", "cancelled"].includes(activeJob.status) && (
                    <button
                      onClick={() => api.cancelJob(activeJob.id)}
                      className="text-xs px-2.5 py-1 rounded-lg bg-rose-500/20 text-rose-300 flex items-center gap-1"
                    >
                      <Square className="w-3 h-3" /> Stop
                    </button>
                  )}
                </div>

                {activeJob?.error && (
                  <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs space-y-1">
                    <div className="font-semibold text-rose-300 flex items-center gap-1">
                      <AlertTriangle className="w-3.5 h-3.5" /> {activeJob.error.title}
                    </div>
                    <div className="text-slate-300">{activeJob.error.explanation}</div>
                    <div className="text-amber-300">Fix: {activeJob.error.suggested_fix}</div>
                  </div>
                )}

                <div className="bg-slate-950/90 rounded-xl p-3 h-36 overflow-y-auto font-mono text-[11px] text-slate-300 space-y-1">
                  {jobLogs.length === 0 ? (
                    <span className="text-slate-600">Ready. Upload an image and click Create 3D Object.</span>
                  ) : (
                    jobLogs.map((l, i) => <div key={i}>{l}</div>)
                  )}
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {activeTab === "projects" && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-4 glass-panel rounded-2xl p-5 space-y-3">
              <h2 className="text-lg font-bold">My 3D Projects</h2>
              <div className="space-y-2 max-h-[75vh] overflow-y-auto">
                {projects.map((p) => (
                  <div
                    key={p.id}
                    className={`p-3 rounded-xl border flex items-center justify-between cursor-pointer transition ${
                      selectedProject?.id === p.id ? "border-amber-500/50 bg-amber-500/10" : "border-slate-800 bg-slate-900/50"
                    }`}
                    onClick={() => selectProject(p.id)}
                  >
                    <div className="min-w-0">
                      <div className="font-medium text-sm truncate">{p.name}</div>
                      <div className="text-xs text-slate-400">{p.status}</div>
                    </div>
                    <button
                      onClick={async (e) => {
                        e.stopPropagation();
                        await api.deleteProject(p.id);
                        await refreshAll();
                      }}
                      className="p-1.5 text-slate-500 hover:text-rose-400"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="lg:col-span-8 glass-panel rounded-2xl p-5 space-y-4">
              {selectedProject ? (
                <>
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="text-lg font-bold">{selectedProject.name}</h3>
                      <p className="text-xs text-slate-400">{selectedProject.prompt}</p>
                    </div>
                    {selectedProject.blend_file && (
                      <button
                        onClick={() => api.openInBlender(selectedProject.id)}
                        className="px-3 py-2 rounded-xl bg-amber-500 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
                      >
                        <ExternalLink className="w-3.5 h-3.5" /> Reopen in Blender
                      </button>
                    )}
                  </div>
                  <Viewport3D
                    glbUrl={glbAsset ? api.assetUrl(glbAsset.id) : null}
                    canOpenBlender={Boolean(selectedProject.blend_file)}
                    onOpenBlender={() => api.openInBlender(selectedProject.id)}
                  />
                </>
              ) : (
                <p className="text-sm text-slate-400">Select a project on the left to inspect its 3D model and reopen in Blender.</p>
              )}
            </div>
          </div>
        )}

        {activeTab === "models" && (
          <div className="glass-panel rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold">AI & Image-to-3D Models</h2>
                <p className="text-xs text-slate-400">Local Ollama models + GPU Image-to-3D reconstruction.</p>
              </div>
              <button
                onClick={async () => {
                  const res = await api.testModel(activeLlm);
                  alert(`Model ${res.model} responded:\n${res.reply}`);
                }}
                className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs"
              >
                Test Active Model ({activeLlm})
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {models.map((m) => (
                <div key={m.name} className="p-4 rounded-xl border border-slate-800 bg-slate-900/60 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-white flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-amber-400" /> {m.name}
                    </span>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${m.installed ? "bg-emerald-500/20 text-emerald-300" : "bg-slate-800 text-slate-400"}`}>
                      {m.installed ? "Installed" : "Not Installed"}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400">{m.actual_size_gb} GB • {m.notes}</p>
                  {m.installed && (
                    <button
                      onClick={async () => {
                        await api.selectModel(m.name, m.vision_supported ? "vision" : "language");
                        await refreshAll();
                      }}
                      className="px-3 py-1.5 rounded-lg bg-amber-500/20 text-amber-300 text-xs hover:bg-amber-500/30"
                    >
                      {m.is_active || m.is_vision_active ? "Active" : "Set Active"}
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === "settings" && (
          <div className="glass-panel rounded-2xl p-6 space-y-4 max-w-2xl">
            <h2 className="text-xl font-bold">Settings</h2>
            <div>
              <label className="text-xs text-slate-400 block mb-1">Blender Executable Path</label>
              <div className="flex gap-2">
                <input
                  value={customBlenderPath}
                  onChange={(e) => setCustomBlenderPath(e.target.value)}
                  placeholder="C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
                  className="flex-1 rounded-xl bg-slate-900 border border-slate-700 px-3 py-2 text-sm"
                />
                <button
                  onClick={async () => {
                    const res = await api.detectBlender(customBlenderPath || undefined);
                    await refreshAll();
                    alert(res.installed ? `Detected: ${res.version} (${res.path})` : "Blender not found.");
                  }}
                  className="px-4 py-2 rounded-xl bg-amber-500 text-slate-950 font-semibold text-sm"
                >
                  Detect
                </button>
              </div>
            </div>
            {systemInfo && (
              <div className="text-xs text-slate-400 space-y-1 pt-2 border-t border-slate-800">
                <div>GPU: {systemInfo.gpu.name} ({systemInfo.gpu.vram_total_mb} MB VRAM)</div>
                <div>RAM: {systemInfo.ram.available_gb} / {systemInfo.ram.total_gb} GB free</div>
                <div>Disk: {systemInfo.disk.free_gb} GB free</div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
