"""Install the bundled agent instructions. Also runs offline from npm without Click."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

if __name__ == "__main__":
    # npm passes its own package version to the standalone postinstall script.
    VERSION = sys.argv[1]
else:
    from . import __version__ as VERSION


def source() -> Path:
    package = Path(__file__).resolve().parent
    skill = package / "SKILL.md"
    if not skill.exists() and package.parent.name == "src":
        # Only the source checkout and npm package use a root-level file.
        root = package.parent.parent
        if (root / "bin" / "postinstall.js").is_file() or (root / "setup.py").is_file():
            skill = root / "SKILL.md"
    if skill.is_symlink() or not skill.is_file():
        raise FileNotFoundError("Bundled SKILL.md is missing or symlinked")
    return skill


def _target(agent: str) -> tuple[Path, bool]:
    home = Path.home()
    if agent == "claude":
        root = Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude").expanduser()
        return root, root.is_dir()
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
    agents = home / ".agents"
    # Avoid registering a second copy alongside an existing legacy Codex skill.
    legacy = codex / "skills" / "stata-cli"
    if (legacy.is_dir() or legacy.is_symlink()) and not (agents / "skills" / "stata-cli").exists():
        agents = codex
    return agents, codex.is_dir() or (agents / "skills").is_dir()


def _write(path: Path, data: bytes, *, replace: bool) -> None:
    if not replace:
        with path.open("xb") as out:
            out.write(data)
        return
    out = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(out.name)
    try:
        with out:
            out.write(data)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _sync(root: Path, action: str) -> str:
    folder = root / "skills" / "stata-cli"
    skill = folder / "SKILL.md"
    state = folder / ".stata-cli.json"
    if not root.is_absolute() or any(p.is_symlink() for p in (root, folder.parent, folder, skill, state)):
        return "protected"
    if (skill.exists() and not skill.is_file()) or (state.exists() and not state.is_file()):
        return "protected"

    if state.is_file():
        meta = json.loads(state.read_text(encoding="utf-8"))
        if not isinstance(meta, dict) or meta.get("owner") != "stata-cli":
            return "protected"
    else:
        meta = {}
    installed = skill.is_file()
    if installed:
        if not meta.get("sha256") or skill.stat().st_size > 1024 * 1024:
            return "protected"
        if hashlib.sha256(skill.read_bytes()).hexdigest() != meta["sha256"]:
            return "modified"
    elif meta.get("disabled") and action != "install":
        return "disabled"
    elif action == "status":
        return "missing"

    if action == "uninstall":
        folder.mkdir(parents=True, exist_ok=True)
        if installed:
            skill.unlink()
        _write(state, b'{"owner":"stata-cli","disabled":true}\n', replace=bool(meta))
        return "removed" if installed else "disabled"

    content = source().read_bytes()
    if not content.replace(b"\r\n", b"\n").startswith(b"---\nname: stata-cli\n"):
        raise ValueError("Unexpected SKILL.md name")
    digest = hashlib.sha256(content).hexdigest()
    if installed:
        previous = tuple(map(int, str(meta.get("version", "")).split(".")))
        if previous > tuple(map(int, VERSION.split("."))):
            return "newer"
        if meta["sha256"] == digest and meta["version"] == VERSION:
            return "current"
        if action == "status":
            return "outdated"

    folder.mkdir(parents=True, exist_ok=True)
    record = {"owner": "stata-cli", "sha256": digest, "version": VERSION}
    _write(skill, content, replace=installed)
    _write(state, json.dumps(record).encode(), replace=bool(meta))
    return "updated" if installed else "installed"


def manage(action: str, agent: str = "all") -> list[dict]:
    results = []
    for name in ("codex", "claude"):
        if agent not in ("all", name):
            continue
        row = {"agent": name, "path": ""}
        try:
            root, detected = _target(name)
            row["path"] = str(root / "skills" / "stata-cli" / "SKILL.md")
            if not detected and action == "auto":
                continue
            if not detected and action == "uninstall":
                row["status"] = "missing"
                results.append(row)
                continue
            row["status"] = _sync(root, action)
        except (OSError, RuntimeError, ValueError) as exc:
            row.update(status="error", error=str(exc))
        results.append(row)
    return results


def auto_register() -> None:
    if os.environ.get("STATA_CLI_AUTO_SKILL", "").lower() in ("0", "false", "no", "off"):
        return
    # A missing or read-only home must never break Stata or its JSON protocol.
    manage("auto")


if __name__ == "__main__":
    auto_register()
