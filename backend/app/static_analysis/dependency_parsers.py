import json
import re
from pathlib import Path


def parse_requirements_txt(path: Path, dependencies: dict[str, str]) -> None:
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                pkg = re.split(r"[=><~]", line)[0].strip()
                if pkg:
                    dependencies[pkg] = "requirements.txt"
    except Exception:
        pass


def parse_package_json(path: Path, dependencies: dict[str, str]) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
        for k in ("dependencies", "devDependencies"):
            for pkg in data.get(k, {}):
                dependencies[pkg] = f"package.json ({k})"
    except Exception:
        pass


def parse_pyproject_toml(path: Path, dependencies: dict[str, str]) -> None:
    try:
        content = path.read_text(encoding="utf-8", errors="ignore")
        matches = re.findall(r'["\']([a-zA-Z0-9_\-]+)(?:[><=~^].*?)?["\']', content)
        for m in matches[:30]:
            dependencies.setdefault(m, "pyproject.toml")
    except Exception:
        pass


def parse_go_mod(path: Path, dependencies: dict[str, str]) -> None:
    try:
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and not parts[0].startswith("//"):
                dependencies[parts[0]] = "go.mod"
    except Exception:
        pass
