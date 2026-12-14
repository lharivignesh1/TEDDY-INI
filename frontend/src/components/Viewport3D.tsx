import { OrbitControls, Stage, useGLTF } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { Box, ExternalLink, RotateCw } from "lucide-react";
import { Suspense, useState } from "react";

function GlbModel({ url }: { url: string }) {
  const { scene } = useGLTF(url);
  return <primitive object={scene} />;
}

export function Viewport3D({
  glbUrl,
  onOpenBlender,
  canOpenBlender,
}: {
  glbUrl?: string | null;
  onOpenBlender?: () => void;
  canOpenBlender?: boolean;
}) {
  const [autoRotate, setAutoRotate] = useState(true);

  if (!glbUrl) {
    return (
      <div className="h-[420px] rounded-2xl border border-slate-800/80 bg-slate-900/40 flex flex-col items-center justify-center text-center p-6 gap-3">
        <div className="w-12 h-12 rounded-2xl bg-slate-800/80 flex items-center justify-center text-amber-400">
          <Box className="w-6 h-6" />
        </div>
        <div>
          <p className="text-sm font-medium text-slate-200">3D Viewport Ready</p>
          <p className="text-xs text-slate-400 mt-1">
            Upload a reference image and click Create 3D Object to inspect your model here and in Blender.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-[420px] rounded-2xl border border-slate-800/80 bg-gradient-to-b from-slate-900 to-slate-950 overflow-hidden relative">
      <div className="absolute top-3 right-3 z-10 flex items-center gap-2">
        <button
          onClick={() => setAutoRotate((r) => !r)}
          className={`px-2.5 py-1.5 rounded-lg text-xs font-medium backdrop-blur-md border transition flex items-center gap-1.5 ${
            autoRotate
              ? "bg-amber-500/20 border-amber-500/40 text-amber-300"
              : "bg-slate-900/70 border-slate-700 text-slate-300"
          }`}
        >
          <RotateCw className="w-3.5 h-3.5" /> {autoRotate ? "Orbiting" : "Paused"}
        </button>
        {canOpenBlender && onOpenBlender && (
          <button
            onClick={onOpenBlender}
            className="px-3 py-1.5 rounded-lg text-xs font-semibold bg-amber-500 hover:bg-amber-400 text-slate-950 flex items-center gap-1.5 shadow-lg"
          >
            <ExternalLink className="w-3.5 h-3.5" /> Open in Blender
          </button>
        )}
      </div>

      <Canvas shadows camera={{ position: [2.4, 1.8, 2.8], fov: 42 }}>
        <Suspense fallback={null}>
          <Stage environment="city" intensity={0.75} adjustCamera>
            <GlbModel url={glbUrl} />
          </Stage>
          <OrbitControls makeDefault autoRotate={autoRotate} autoRotateSpeed={2.2} />
        </Suspense>
      </Canvas>
    </div>
  );
}
