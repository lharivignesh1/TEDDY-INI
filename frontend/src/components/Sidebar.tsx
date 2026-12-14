import { Box, Cpu, FolderKanban, Settings, Sparkles } from "lucide-react";
import { useTeddyStore } from "../stores/useTeddyStore";
import type { NavTab } from "../types/teddy";

const NAV_ITEMS: { id: NavTab; label: string; icon: typeof Box }[] = [
  { id: "create", label: "3D Studio", icon: Box },
  { id: "projects", label: "My Projects", icon: FolderKanban },
  { id: "models", label: "AI & Models", icon: Cpu },
  { id: "settings", label: "Settings", icon: Settings },
];

export function Sidebar() {
  const { activeTab, setActiveTab, backendOnline, ollamaRunning, blenderInstalled, systemInfo } = useTeddyStore();

  return (
    <aside className="w-60 shrink-0 border-r border-slate-800/70 bg-slate-950/90 p-4 flex flex-col justify-between">
      <div>
        <div className="flex items-center gap-3 px-2 py-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center shadow-lg shadow-amber-500/20">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="font-bold text-lg tracking-tight text-white">TEDDY</h1>
            <p className="text-[11px] text-amber-400/90 font-medium">3D Creation Studio</p>
          </div>
        </div>

        <nav className="space-y-1.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  active
                    ? "bg-gradient-to-r from-amber-500/20 to-orange-500/10 text-amber-300 border border-amber-500/30 shadow-sm"
                    : "text-slate-400 hover:text-slate-100 hover:bg-slate-900/70"
                }`}
              >
                <Icon className="w-4 h-4" />
                {item.label}
              </button>
            );
          })}
        </nav>
      </div>

      <div className="glass-panel rounded-xl p-3 space-y-2 text-xs">
        <div className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">System Status</div>
        <div className="flex items-center justify-between">
          <span className="text-slate-400">Backend</span>
          <span className={backendOnline ? "text-emerald-400" : "text-rose-400"}>
            {backendOnline ? "● Online" : "○ Offline"}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-slate-400">Local AI</span>
          <span className={ollamaRunning ? "text-emerald-400" : "text-amber-400"}>
            {ollamaRunning ? "● Ready" : "○ Stopped"}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-slate-400">Blender</span>
          <span className={blenderInstalled ? "text-emerald-400" : "text-amber-400"}>
            {blenderInstalled ? "● Ready" : "○ Missing"}
          </span>
        </div>
        {systemInfo?.gpu.available && (
          <div className="pt-1 border-t border-slate-800/80 text-[10px] text-slate-400 truncate">
            GPU: {systemInfo.gpu.name}
          </div>
        )}
      </div>
    </aside>
  );
}
