import json
import os
from pathlib import Path
import yaml
from app.config import settings


def extract_openapi_endpoints(spec_path: Path, root: Path) -> list[dict]:
    content = spec_path.read_text(encoding="utf-8", errors="ignore")
    data = yaml.safe_load(content) if spec_path.suffix.lower() in (".yaml", ".yml") else json.loads(content)
    paths = data.get("paths", {}) if isinstance(data, dict) else {}
    rel_src = str(spec_path.relative_to(root)).replace("\\", "/")
    endpoints: list[dict] = []
    for ep_path, methods in paths.items():
        if not isinstance(methods, dict):
            continue
        for method in methods:
            if method.upper() in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                endpoints.append({"method": method.upper(), "path": ep_path, "source": rel_src})
    return endpoints


def scan_openapi_specs(repo_path: str, spec_names: set[str]) -> list[dict]:
    root = Path(repo_path)
    root_resolved = root.resolve()
    max_bytes = settings.MAX_FILE_SIZE_BYTES
    specs: list[dict] = []
    for walk_root, dirs, files in os.walk(repo_path, followlinks=False):
        dirs[:] = [
            d for d in dirs
            if d not in (".git", "node_modules", "venv", ".venv") and not os.path.islink(os.path.join(walk_root, d))
        ]
        for fname in files:
            p = Path(walk_root) / fname
            if fname.lower() not in spec_names or p.is_symlink():
                continue
            try:
                if p.resolve().is_relative_to(root_resolved) and p.stat().st_size <= max_bytes:
                    specs.append({"file": str(p.relative_to(root)).replace("\\", "/"), "endpoints": extract_openapi_endpoints(p, root)})
            except Exception:
                pass
    return specs
