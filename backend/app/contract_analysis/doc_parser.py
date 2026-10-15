import os
import re
import json
import yaml
from pathlib import Path

class DocAndContractParser:
    """Parses README, OpenAPI specs, environment configurations, and CI/CD workflows."""

    ENDPOINT_DOC_REGEX = re.compile(r"\b(GET|POST|PUT|DELETE|PATCH)\s+([/][a-zA-Z0-9_\-/{}:]+)")
    ENV_VAR_REGEX = re.compile(r"\b([A-Z][A-Z0-9_]{3,})\b")

    @classmethod
    def parse_readme(cls, repo_path: str) -> dict:
        root = Path(repo_path)
        for name in ("README.md", "readme.md", "README.rst", "README"):
            readme_path = root / name
            if readme_path.exists():
                try:
                    content = readme_path.read_text(encoding="utf-8", errors="ignore")
                    endpoints = []
                    for method, ep in cls.ENDPOINT_DOC_REGEX.findall(content):
                        endpoints.append({"method": method.upper(), "path": ep, "source": name})
                    env_vars = set(cls.ENV_VAR_REGEX.findall(content))
                    return {
                        "has_readme": True,
                        "file": name,
                        "endpoints": endpoints,
                        "env_vars": list(env_vars),
                        "content": content
                    }
                except Exception:
                    pass
        return {"has_readme": False, "file": None, "endpoints": [], "env_vars": [], "content": ""}

    @classmethod
    def parse_openapi_specs(cls, repo_path: str) -> list[dict]:
        root = Path(repo_path)
        specs = []
        for p in root.rglob("*"):
            if p.is_file() and p.name.lower() in ("openapi.json", "swagger.json", "openapi.yaml", "openapi.yml", "swagger.yaml"):
                if any(x in str(p) for x in (".git", "node_modules", "venv")):
                    continue
                try:
                    endpoints = []
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    data = yaml.safe_load(content) if p.suffix.lower() in (".yaml", ".yml") else json.loads(content)
                    paths = data.get("paths", {})
                    for ep_path, methods in paths.items():
                        if isinstance(methods, dict):
                            for m in methods.keys():
                                if m.upper() in ("GET", "POST", "PUT", "DELETE", "PATCH"):
                                    endpoints.append({
                                        "method": m.upper(),
                                        "path": ep_path,
                                        "source": str(p.relative_to(root)).replace("\\", "/")
                                    })
                    specs.append({"file": str(p.relative_to(root)).replace("\\", "/"), "endpoints": endpoints})
                except Exception:
                    pass
        return specs

    @classmethod
    def parse_env_configs(cls, repo_path: str) -> dict:
        root = Path(repo_path)
        declared_vars = set()
        config_files = []
        for pattern in (".env.example", ".env.sample", ".env.template", "docker-compose.yml", "docker-compose.yaml"):
            p = root / pattern
            if p.exists():
                config_files.append(pattern)
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    declared_vars.update(cls.ENV_VAR_REGEX.findall(content))
                except Exception:
                    pass
        return {"config_files": config_files, "declared_vars": list(declared_vars)}

    @classmethod
    def parse_cicd_workflows(cls, repo_path: str) -> list[dict]:
        root = Path(repo_path)
        wf_dir = root / ".github" / "workflows"
        workflows = []
        if wf_dir.exists():
            for p in wf_dir.glob("*.y*ml"):
                try:
                    content = p.read_text(encoding="utf-8", errors="ignore")
                    data = yaml.safe_load(content)
                    workflows.append({
                        "file": str(p.relative_to(root)).replace("\\", "/"),
                        "raw": content,
                        "parsed": data
                    })
                except Exception:
                    pass
        return workflows
