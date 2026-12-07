import re
from pathlib import Path
import yaml
from app.config import settings
from app.contract_analysis.doc_parser_helpers import scan_openapi_specs


class DocAndContractParser:
    """Parses README, OpenAPI specs, environment configurations, and CI/CD workflows."""

    ENDPOINT_DOC_REGEX = re.compile(r"\b(GET|POST|PUT|DELETE|PATCH)\s+([/][a-zA-Z0-9_\-/{}:]+)")
    ENV_VAR_REGEX = re.compile(r"\b([A-Z][A-Z0-9_]{3,})\b")
    SPEC_NAMES = {"openapi.json", "swagger.json", "openapi.yaml", "openapi.yml", "swagger.yaml"}

    @classmethod
    def parse_readme(cls, repo_path: str) -> dict:
        root = Path(repo_path)
        root_resolved = root.resolve()
        max_bytes = settings.MAX_FILE_SIZE_BYTES
        for name in ("README.md", "readme.md", "README.rst", "README"):
            readme_path = root / name
            if readme_path.exists() and not readme_path.is_symlink():
                try:
                    if not readme_path.resolve().is_relative_to(root_resolved) or readme_path.stat().st_size > max_bytes:
                        continue
                    content = readme_path.read_text(encoding="utf-8", errors="ignore")
                    endpoints = [{"method": m.upper(), "path": ep, "source": name} for m, ep in cls.ENDPOINT_DOC_REGEX.findall(content)]
                    return {
                        "has_readme": True,
                        "file": name,
                        "endpoints": endpoints,
                        "env_vars": list(set(cls.ENV_VAR_REGEX.findall(content))),
                        "content": content,
                    }
                except Exception:
                    pass
        return {"has_readme": False, "file": None, "endpoints": [], "env_vars": [], "content": ""}

    @classmethod
    def parse_openapi_specs(cls, repo_path: str) -> list[dict]:
        return scan_openapi_specs(repo_path, cls.SPEC_NAMES)

    @classmethod
    def parse_env_configs(cls, repo_path: str) -> dict:
        root = Path(repo_path)
        declared_vars: set[str] = set()
        config_files: list[str] = []
        for pattern in (".env.example", ".env.sample", ".env.template", "docker-compose.yml", "docker-compose.yaml"):
            p = root / pattern
            if p.exists():
                config_files.append(pattern)
                try:
                    declared_vars.update(cls.ENV_VAR_REGEX.findall(p.read_text(encoding="utf-8", errors="ignore")))
                except Exception:
                    pass
        return {"config_files": config_files, "declared_vars": list(declared_vars)}

    @classmethod
    def parse_cicd_workflows(cls, repo_path: str) -> list[dict]:
        wf_dir = Path(repo_path) / ".github" / "workflows"
        if not wf_dir.exists():
            return []
        workflows: list[dict] = []
        for p in wf_dir.glob("*.y*ml"):
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
                workflows.append({
                    "file": str(p.relative_to(Path(repo_path))).replace("\\", "/"),
                    "raw": content,
                    "parsed": yaml.safe_load(content),
                })
            except Exception:
                pass
        return workflows
