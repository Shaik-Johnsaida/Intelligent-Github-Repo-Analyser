import os
import json
import re
from pathlib import Path

class DependencyExtractor:
    """Extracts declared third-party dependencies and manifests from repository."""

    @staticmethod
    def extract_dependencies(repo_path: str) -> dict:
        root = Path(repo_path)
        dependencies = {}
        manifests_found = []

        # 1. Python: requirements.txt
        req_file = root / "requirements.txt"
        if req_file.exists():
            manifests_found.append("requirements.txt")
            try:
                with open(req_file, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            pkg = re.split(r"[=><~]", line)[0].strip()
                            if pkg:
                                dependencies[pkg] = "requirements.txt"
            except Exception:
                pass

        # 2. Node.js: package.json
        pkg_file = root / "package.json"
        if pkg_file.exists():
            manifests_found.append("package.json")
            try:
                with open(pkg_file, "r", encoding="utf-8", errors="ignore") as f:
                    data = json.load(f)
                    for k in ("dependencies", "devDependencies"):
                        for pkg, ver in data.get(k, {}).items():
                            dependencies[pkg] = f"package.json ({k})"
            except Exception:
                pass

        # 3. Python: pyproject.toml
        pyproject_file = root / "pyproject.toml"
        if pyproject_file.exists():
            manifests_found.append("pyproject.toml")
            try:
                with open(pyproject_file, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                    matches = re.findall(r'["\']([a-zA-Z0-9_\-]+)(?:[><=~^].*?)?["\']', content)
                    for m in matches[:30]:
                        if m not in dependencies:
                            dependencies[m] = "pyproject.toml"
            except Exception:
                pass

        # 4. Go: go.mod
        go_mod = root / "go.mod"
        if go_mod.exists():
            manifests_found.append("go.mod")
            try:
                with open(go_mod, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) >= 2 and not parts[0].startswith("//"):
                            dependencies[parts[0]] = "go.mod"
            except Exception:
                pass

        total_deps = len(dependencies)
        dep_risk_score = min(100.0, round(total_deps * 1.8, 1))

        return {
            "total_dependencies": total_deps,
            "manifests_found": manifests_found,
            "dependencies": dependencies,
            "dependency_risk_score": dep_risk_score
        }
