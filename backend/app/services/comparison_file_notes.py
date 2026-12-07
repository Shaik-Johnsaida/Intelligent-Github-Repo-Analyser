def describe_file_signal_changes(
    status: str,
    delta: float,
    comp_b: int,
    comp_a: int,
    comm_b: int,
    comm_a: int,
    bug_b: int,
    bug_a: int,
    test_b: bool,
    test_a: bool,
    own_b: float,
    own_a: float,
) -> list[str]:
    changes: list[str] = []
    if status in ("added", "removed"):
        changes.append("new file added" if status == "added" else "file removed")

    comp_diff = comp_a - comp_b
    if comp_diff != 0:
        changes.append(f"complexity {comp_diff:+d}")

    bug_diff = bug_a - bug_b
    if bug_diff > 0:
        changes.append(f"{bug_diff} new bug-fix {'commit' if bug_diff == 1 else 'commits'}")
    elif bug_diff < 0:
        changes.append(f"bug-fix count {bug_diff:+d}")

    comm_diff = comm_a - comm_b
    if comm_diff > 0 and comm_diff != bug_diff:
        changes.append(f"{comm_diff:+d} commits")

    if test_b != test_a:
        changes.append("test file now exists" if test_a else "test coverage lost")

    own_diff = round(own_a - own_b, 1)
    if abs(own_diff) >= 1.0:
        changes.append(f"top owner share {own_diff:+.1f}%")

    return changes or [f"composite score {delta:+.1f}"]
