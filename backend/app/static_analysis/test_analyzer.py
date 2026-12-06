import re
from pathlib import Path

class TestAnalyzer:
    """Analyzes test presence, test frameworks, and test-to-source file protection ratio."""

    TEST_PATTERNS = [
        re.compile(r"^test_.*\.py$"),
        re.compile(r".*_test\.py$"),
        re.compile(r".*\.(?:test|spec)\.(?:js|ts|jsx|tsx)$"),
        re.compile(r".*_test\.go$"),
        re.compile(r"Test.*\.java$"),
    ]

    FRAMEWORK_SIGNATURES = {
        "pytest": ("import pytest", "from pytest", "pytest.ini", "conftest.py"),
        "unittest": ("import unittest", "from unittest"),
        "jest": ("describe(", "test(", "expect(", "jest.config"),
        "mocha": ("describe(", "it(", "mocha"),
        "go test": ("testing.T", "_test.go"),
        "junit": ("org.junit", "@Test")
    }

    @staticmethod
    def analyze(repo_path: str, files_list: list[dict]) -> dict:
        root = Path(repo_path)
        test_files = []
        source_files = []
        frameworks_detected = set()

        for f in files_list:
            path = f["path"]
            filename = Path(path).name
            is_test = any(pattern.match(filename) for pattern in TestAnalyzer.TEST_PATTERNS)
            if "tests/" in path or "test/" in path or "__tests__/" in path:
                is_test = True

            if is_test:
                test_files.append(path)
                # Check framework signatures (skip symlinks & oversized files)
                from app.config import settings
                full_p = root / path
                try:
                    if (
                        full_p.exists()
                        and not full_p.is_symlink()
                        and full_p.resolve().is_relative_to(root.resolve())
                        and full_p.stat().st_size <= settings.MAX_FILE_SIZE_BYTES
                    ):
                        content = full_p.read_text(encoding="utf-8", errors="ignore")
                        for fw, sigs in TestAnalyzer.FRAMEWORK_SIGNATURES.items():
                            if any(sig in content for sig in sigs):
                                frameworks_detected.add(fw)
                except Exception:
                    pass
            else:
                if f.get("loc", 0) > 0 and not path.endswith((".md", ".json", ".yaml", ".yml")):
                    source_files.append(path)

        total_source = len(source_files)
        total_tests = len(test_files)
        has_tests = total_tests > 0

        # Map tests to source files
        protected_sources = set()
        for t in test_files:
            clean_name = re.sub(r"(?:^test_|_test|\.(?:test|spec))", "", Path(t).stem)
            for s in source_files:
                if clean_name.lower() in Path(s).stem.lower():
                    protected_sources.add(s)

        protection_ratio = round((len(protected_sources) / max(total_source, 1)) * 100, 1) if total_source > 0 else 0.0
        
        # Test risk score: higher means higher risk (fewer tests)
        if not has_tests:
            test_risk_score = 90.0
            test_level = "CRITICAL"
            summary = "No automated tests detected in repository."
        elif protection_ratio < 25.0:
            test_risk_score = 75.0
            test_level = "HIGH"
            summary = f"Low test protection: only {protection_ratio}% of source files have associated tests."
        elif protection_ratio < 60.0:
            test_risk_score = 45.0
            test_level = "MEDIUM"
            summary = f"Moderate test protection: {protection_ratio}% source coverage mapping."
        else:
            test_risk_score = 15.0
            test_level = "LOW"
            summary = f"Healthy test protection: {protection_ratio}% source coverage mapping."

        return {
            "has_tests": has_tests,
            "total_test_files": total_tests,
            "total_source_files": total_source,
            "protection_ratio": protection_ratio,
            "frameworks": list(frameworks_detected),
            "test_risk_score": test_risk_score,
            "test_level": test_level,
            "summary": summary,
            "test_files": test_files[:50],
            "protected_sources": sorted(protected_sources),
            "unprotected_sources_sample": [s for s in source_files if s not in protected_sources][:20]
        }
