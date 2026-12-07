from pathlib import Path
from app.static_analysis.dependency_parsers import (
    parse_go_mod,
    parse_package_json,
    parse_pyproject_toml,
    parse_requirements_txt,
)

MANIFEST_PARSERS = (
    ("requirements.txt", parse_requirements_txt),
    ("package.json", parse_package_json),
    ("pyproject.toml", parse_pyproject_toml),
    ("go.mod", parse_go_mod),
)


class DependencyExtractor:
    """Extracts declared third-party dependencies and manifests from repository."""

    @staticmethod
    def extract_dependencies(repo_path: str) -> dict:
        root = Path(repo_path)
        dependencies: dict[str, str] = {}
        manifests_found: list[str] = []

        for filename, parser in MANIFEST_PARSERS:
            manifest_path = root / filename
            if manifest_path.exists():
                manifests_found.append(filename)
                parser(manifest_path, dependencies)

        total_deps = len(dependencies)
        dep_risk_score = min(100.0, round(total_deps * 1.8, 1))

        return {
            "total_dependencies": total_deps,
            "manifests_found": manifests_found,
            "dependencies": dependencies,
            "dependency_risk_score": dep_risk_score,
        }
