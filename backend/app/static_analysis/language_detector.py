import os
from collections import defaultdict
from pathlib import Path
from typing import Optional
from app.config import settings
from app.repository_mining.cloner import check_deadline
from app.static_analysis.language_helpers import (
    ALL_RECOGNIZED_EXTENSIONS,
    IGNORE_DIRS,
    IGNORE_FILENAMES,
    NON_CODE_EXTENSIONS,
    SOURCE_CODE_EXTENSIONS,
    compute_language_breakdown,
    inspect_file_entry,
)

__all__ = [
    "SOURCE_CODE_EXTENSIONS",
    "NON_CODE_EXTENSIONS",
    "ALL_RECOGNIZED_EXTENSIONS",
    "IGNORE_DIRS",
    "IGNORE_FILENAMES",
    "LanguageDetector",
]


class LanguageDetector:
    """Scans repository files, strictly separating executable source code from documentation and assets."""

    @staticmethod
    def is_source_code(path: str) -> bool:
        return Path(path).suffix.lower() in SOURCE_CODE_EXTENSIONS

    @staticmethod
    def analyze(repo_path: str, deadline: Optional[float] = None) -> dict:
        p = Path(repo_path)
        root_resolved = p.resolve()
        lang_files: dict[str, int] = defaultdict(int)
        file_list: list[dict] = []
        source_files: list[dict] = []
        non_code_files: list[dict] = []
        total_loc = 0
        source_loc = 0
        max_files = settings.MAX_FILES_TO_SCAN
        max_file_bytes = settings.MAX_FILE_SIZE_BYTES
        truncated = False

        for root, dirs, files in os.walk(repo_path, followlinks=False):
            check_deadline(deadline)
            dirs[:] = [
                d for d in dirs
                if d not in IGNORE_DIRS and not d.startswith(".") and not os.path.islink(os.path.join(root, d))
            ]
            for fname in files:
                if len(file_list) >= max_files:
                    truncated = True
                    break
                if fname in IGNORE_FILENAMES:
                    continue
                item = inspect_file_entry(Path(root) / fname, p, root_resolved, max_file_bytes)
                if item is None:
                    continue
                lang_files[item["language"]] += 1
                total_loc += item["loc"]
                file_list.append(item)
                (source_files if item["is_source_code"] else non_code_files).append(item)
                source_loc += item["loc"] if item["is_source_code"] else 0
            if truncated:
                break

        source_percentages, primary_language = compute_language_breakdown(source_files, source_loc)
        return {
            "total_files": len(file_list),
            "source_files_count": len(source_files),
            "non_code_files_count": len(non_code_files),
            "total_loc": total_loc,
            "source_loc": source_loc,
            "primary_language": primary_language,
            "language_percentages": source_percentages,
            "language_files": dict(lang_files),
            "files": file_list,
            "source_files": source_files,
            "non_code_files": non_code_files,
            "scan_truncated": truncated,
        }
