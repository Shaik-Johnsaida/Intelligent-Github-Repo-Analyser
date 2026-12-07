from pathlib import Path
from app.config import settings


def detect_frameworks_in_file(root: Path, root_resolved: Path, path: str, framework_signatures: dict) -> set[str]:
    found: set[str] = set()
    full_p = root / path
    try:
        within_root = full_p.exists() and not full_p.is_symlink() and full_p.resolve().is_relative_to(root_resolved)
        if within_root and full_p.stat().st_size <= settings.MAX_FILE_SIZE_BYTES:
            content = full_p.read_text(encoding="utf-8", errors="ignore")
            for fw, sigs in framework_signatures.items():
                if any(sig in content for sig in sigs):
                    found.add(fw)
    except Exception:
        pass
    return found


def score_test_protection(has_tests: bool, protection_ratio: float) -> tuple[float, str, str]:
    if not has_tests:
        return 90.0, "CRITICAL", "No automated tests detected in repository."
    if protection_ratio < 25.0:
        return 75.0, "HIGH", f"Low test protection: only {protection_ratio}% of source files have associated tests."
    if protection_ratio < 60.0:
        return 45.0, "MEDIUM", f"Moderate test protection: {protection_ratio}% source coverage mapping."
    return 15.0, "LOW", f"Healthy test protection: {protection_ratio}% source coverage mapping."
