import re
from pathlib import Path
from app.static_analysis.test_analyzer_helpers import (
    detect_frameworks_in_file,
    score_test_protection,
)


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
        "junit": ("org.junit", "@Test"),
    }

    @staticmethod
    def analyze(repo_path: str, files_list: list[dict]) -> dict:
        root = Path(repo_path)
        root_resolved = root.resolve()
        test_files: list[str] = []
        source_files: list[str] = []
        frameworks_detected: set[str] = set()

        for f in files_list:
            path = f["path"]
            filename = Path(path).name
            is_test_dir = "tests/" in path or "test/" in path or "__tests__/" in path
            is_test = is_test_dir or any(p.match(filename) for p in TestAnalyzer.TEST_PATTERNS)

            if is_test:
                test_files.append(path)
                frameworks_detected.update(
                    detect_frameworks_in_file(root, root_resolved, path, TestAnalyzer.FRAMEWORK_SIGNATURES)
                )
            elif f.get("loc", 0) > 0 and not path.endswith((".md", ".json", ".yaml", ".yml")):
                source_files.append(path)

        protected_sources = {
            s
            for t in test_files
            for clean_name in (re.sub(r"(?:^test_|_test|\.(?:test|spec))", "", Path(t).stem).lower(),)
            for s in source_files
            if clean_name in Path(s).stem.lower()
        }

        total_source = len(source_files)
        protection_ratio = round((len(protected_sources) / max(total_source, 1)) * 100, 1) if total_source > 0 else 0.0
        test_risk_score, test_level, summary = score_test_protection(bool(test_files), protection_ratio)

        return {
            "has_tests": bool(test_files),
            "total_test_files": len(test_files),
            "total_source_files": total_source,
            "protection_ratio": protection_ratio,
            "frameworks": sorted(frameworks_detected),
            "test_risk_score": test_risk_score,
            "test_level": test_level,
            "summary": summary,
            "test_files": test_files[:50],
            "protected_sources": sorted(protected_sources),
            "unprotected_sources_sample": [s for s in source_files if s not in protected_sources][:20],
        }
