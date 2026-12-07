import hashlib
import re

# Strict word-boundary patterns to prevent false positives (e.g. "prefix", "fixtures", "postfix")
DEFECT_REGEX = re.compile(
    r"\b(fix|fixed|fixes|bug|bugs|patch|patched|defect|defects|crash|crashes|fault|faults|regression|resolve|resolved|closes|closed)\b",
    re.IGNORECASE,
)
ISSUE_TRACKER_REGEX = re.compile(
    r"(?:fixes\s+#\d+|closes\s+#\d+|resolves\s+#\d+|#\d+|gh-\d+|issue-\d+|[a-zA-Z]{2,}-\d+)",
    re.IGNORECASE,
)
REFACTOR_REGEX = re.compile(
    r"\b(refactor|refactoring|cleanup|clean-up|reorganize|restructure|simplify)\b",
    re.IGNORECASE,
)

MAX_CO_CHANGE_FILES_PER_COMMIT = 50


def hash_author_identifier(identifier: str) -> str:
    """Produces a short non-reversible hash for internal author correlation."""
    return hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()[:12]


def parse_numstat_lines(
    numstat_body: str,
    is_defect_fix: bool,
    author_hash: str,
    file_churn: dict,
    author_file_mods: dict,
) -> tuple[int, int, list[str]]:
    """Parses git log --numstat lines for a single commit and updates file churn stats."""
    commit_insertions = 0
    commit_deletions = 0
    changed_files: list[str] = []
    seen_files: set[str] = set()

    for line in numstat_body.splitlines():
        if not line:
            continue
        cols = line.split("\t", 2)
        if len(cols) != 3:
            continue
        added_str, deleted_str, path = cols
        clean_path = path.strip().replace("\\", "/")
        if not clean_path:
            continue

        added = int(added_str) if added_str.isdigit() else 0
        deleted = int(deleted_str) if deleted_str.isdigit() else 0
        commit_insertions += added
        commit_deletions += deleted

        if clean_path not in seen_files:
            seen_files.add(clean_path)
            changed_files.append(clean_path)
            file_churn[clean_path]["commits"] += 1
            if is_defect_fix:
                file_churn[clean_path]["defect_fixes"] += 1
            author_file_mods[author_hash][clean_path] += 1

        file_churn[clean_path]["added"] += added
        file_churn[clean_path]["deleted"] += deleted

    return commit_insertions, commit_deletions, changed_files


def record_co_changes(changed_files: list[str], co_change_counts: dict) -> None:
    if not (2 <= len(changed_files) <= MAX_CO_CHANGE_FILES_PER_COMMIT):
        return
    for i in range(len(changed_files)):
        for j in range(i + 1, len(changed_files)):
            f1, f2 = sorted([changed_files[i], changed_files[j]])
            co_change_counts[f1][f2] += 1


def normalize_iso_timestamp(committer_iso: str) -> str:
    iso_raw = committer_iso.strip()
    return f"{iso_raw[:-1]}+00:00" if iso_raw.endswith("Z") else iso_raw


def resolve_author_identity(raw_name: str, raw_email: str) -> tuple[str, str]:
    email_val = (raw_email or "unknown@local").strip()
    author_hash = hash_author_identifier(email_val)
    name_val = (raw_name or "").strip()
    author_name = name_val if (name_val and "@" not in name_val) else f"Contributor-{author_hash[:6]}"
    return author_hash, author_name
