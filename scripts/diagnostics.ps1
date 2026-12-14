# TEDDY Environment Diagnostics Script
$ErrorActionPreference = "Continue"

Write-Host "=== TEDDY System Diagnostics ===" -ForegroundColor Cyan

python -c "
import platform, os, shutil, ctypes, subprocess
m = type('M', (ctypes.Structure,), {'_fields_': [('l', ctypes.c_ulong), ('ml', ctypes.c_ulong), ('tp', ctypes.c_ulonglong), ('ap', ctypes.c_ulonglong), ('tpf', ctypes.c_ulonglong), ('apf', ctypes.c_ulonglong), ('tv', ctypes.c_ulonglong), ('av', ctypes.c_ulonglong), ('aev', ctypes.c_ulonglong)]})()
m.l = ctypes.sizeof(m)
ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
d = shutil.disk_usage('C:\\')
print(f'OS: {platform.platform()} ({platform.machine()})')
print(f'CPU Threads: {os.cpu_count()}')
print(f'RAM: {m.tp/1024**3:.2f} GB total, {m.ap/1024**3:.2f} GB available')
print(f'Disk C: {d.total/1024**3:.2f} GB total, {d.free/1024**3:.2f} GB free')
"

foreach ($tool in @("python", "node", "git", "ollama", "rustc", "cargo", "blender", "nvidia-smi")) {
    $cmd = Get-Command $tool -ErrorAction SilentlyContinue
    if ($cmd) {
        Write-Host "[OK] $tool -> $($cmd.Source)" -ForegroundColor Green
    } else {
        Write-Host "[MISSING] $tool" -ForegroundColor Yellow
    }
}
