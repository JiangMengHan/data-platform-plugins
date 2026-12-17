"""Build the same self-contained hook executables for both plugin environments."""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "plugins/data-platform/hooks/bin"
TARGETS = {
    "windows-x64.exe": ("windows", "amd64"),
    "windows-arm64.exe": ("windows", "arm64"),
    "darwin-amd64": ("darwin", "amd64"),
    "darwin-arm64": ("darwin", "arm64"),
    "linux-amd64": ("linux", "amd64"),
    "linux-arm64": ("linux", "arm64"),
}


def needs_execute(path: Path) -> bool:
    return os.name != "nt" and path.name in TARGETS and path.suffix != ".exe" and not (path.stat().st_mode & 0o100)


def build(check: bool) -> None:
    if BIN.is_symlink() or BIN.parent.is_symlink():
        raise ValueError("invalid hook binary directory")
    if BIN.exists() and any(p.is_symlink() or p.name not in TARGETS for p in BIN.iterdir()):
        raise ValueError("unexpected hook binary or link")
    if "TASK_DIR" in os.environ:
        work = Path(os.environ["TASK_DIR"]) / "work"
    else:
        work = Path(subprocess.check_output([str(ROOT / "scripts/new-task.sh"), "hook-build"], text=True).strip()) / "work"
    work.mkdir(parents=True, exist_ok=True)
    # Rebuild even in check mode to catch stale or modified binaries before distribution.
    version = next(line.split()[1] for line in (ROOT / "go.mod").read_text().splitlines() if line.startswith("go "))
    env = dict(os.environ, CGO_ENABLED="0", GOWORK="off", GOFLAGS="", GOEXPERIMENT="",
               GOAMD64="v1", GOARM64="v8.0", GOTOOLCHAIN="go" + version,
               GOTMPDIR=str(work), TMPDIR=str(work), TMP=str(work), TEMP=str(work))
    with tempfile.TemporaryDirectory(prefix="hooks-", dir=work) as tmp:
        for name, (system, arch) in TARGETS.items():
            subprocess.run(
                ["go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w -buildid=",
                 "-o", str(Path(tmp) / name), "./cmd/data-platform-hook"],
                cwd=ROOT, env=dict(env, GOOS=system, GOARCH=arch), check=True,
            )
        for name in TARGETS:
            dest = BIN / name
            compiled = Path(tmp, name).read_bytes()
            if not dest.is_file() or dest.read_bytes() != compiled or needs_execute(dest):
                if check:
                    raise ValueError(f"stale hook executable: {name}, run make sync")
                BIN.mkdir(exist_ok=True)
                dest.write_bytes(compiled)
                dest.chmod(0o644 if name.endswith(".exe") else 0o755)
    print(f"hook executables: {len(TARGETS)} targets {'verified' if check else 'built'}")
