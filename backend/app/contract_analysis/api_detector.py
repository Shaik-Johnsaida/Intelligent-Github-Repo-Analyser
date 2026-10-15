import re
from pathlib import Path

class APIDetector:
    """Extracts declared HTTP API endpoints from source code."""

    # FastAPI / Flask patterns: @app.get("/users"), @router.post("/items")
    PY_ROUTE_PATTERN = re.compile(
        r"@(?:app|router|api|blueprint)\.(get|post|put|delete|patch)\s*\(\s*['\"]([^'\"]+)['\"]",
        re.IGNORECASE
    )

    # Express / Node patterns: app.get('/users', ...), router.post('/items', ...)
    JS_ROUTE_PATTERN = re.compile(
        r"(?:app|router)\.(get|post|put|delete|patch)\s*\(\s*['\"]([^'\"]+)['\"]",
        re.IGNORECASE
    )

    @classmethod
    def extract_endpoints_from_file(cls, filepath: Path, rel_path: str) -> list[dict]:
        endpoints = []
        try:
            content = filepath.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return endpoints

        ext = filepath.suffix.lower()
        if ext == ".py":
            matches = cls.PY_ROUTE_PATTERN.findall(content)
            for method, path in matches:
                endpoints.append({
                    "method": method.upper(),
                    "path": path,
                    "file": rel_path
                })
        elif ext in (".js", ".ts", ".jsx", ".tsx"):
            matches = cls.JS_ROUTE_PATTERN.findall(content)
            for method, path in matches:
                endpoints.append({
                    "method": method.upper(),
                    "path": path,
                    "file": rel_path
                })
        return endpoints

    @classmethod
    def scan_repository_endpoints(cls, repo_path: str, files_list: list[dict]) -> list[dict]:
        root = Path(repo_path)
        all_endpoints = []
        for f in files_list:
            p = root / f["path"]
            if p.exists() and p.is_file():
                endpoints = cls.extract_endpoints_from_file(p, f["path"])
                all_endpoints.extend(endpoints)
        return all_endpoints
