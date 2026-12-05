# SPEC015 VRAM probe - the house PID-scoped process-counter method lifted
# verbatim from colab/run_spec003_gates.py (2026-11-29 corrected method).
# Prints: dedicated_gib,shared_gib,adapter_dedicated_gib,adapter_shared_gib
# for the running llama-server process, or NA values if none is running.
# Execution mechanics only; frozen flags/gates live in
# specs/SPEC015-CTX-CEILING/TEST_SPEC.md.
import subprocess
import sys

PS_VRAM_SAMPLE = r"""
$p = Get-Process llama-server -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Write-Output 'NA,NA,NA,NA'; exit 0 }
function SumGiB($path) {
  try {
    $c = (Get-Counter -Counter $path -ErrorAction Stop).CounterSamples
    if (-not $c) { return 'NA' }
    $v = ($c | Measure-Object -Property CookedValue -Sum).Sum
    if ($null -eq $v) { return 'NA' }
    return [math]::Round($v / 1GB, 3)
  } catch { return 'NA' }
}
function MaxGiB($path) {
  try {
    $c = (Get-Counter -Counter $path -ErrorAction Stop).CounterSamples
    if (-not $c) { return 'NA' }
    $v = ($c | Measure-Object -Property CookedValue -Maximum).Maximum
    if ($null -eq $v) { return 'NA' }
    return [math]::Round($v / 1GB, 3)
  } catch { return 'NA' }
}
$id = $p.Id
Write-Output "PID=$id"
"$(SumGiB "\GPU Process Memory(pid_${id}_*)\Dedicated Usage"),$(SumGiB "\GPU Process Memory(pid_${id}_*)\Shared Usage"),$(MaxGiB '\GPU Adapter Memory(*)\Dedicated Usage'),$(MaxGiB '\GPU Adapter Memory(*)\Shared Usage')"
"""


def main() -> int:
    try:
        out = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", PS_VRAM_SAMPLE],
            text=True,
            timeout=25,
        ).strip()
    except Exception as exc:
        print("PROBE_ERROR=%s" % exc)
        return 1
    for line in out.splitlines():
        if line.startswith("PID="):
            print(line)
        else:
            print("VRAM_GIB=" + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
