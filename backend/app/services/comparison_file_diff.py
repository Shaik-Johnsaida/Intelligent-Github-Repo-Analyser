from app.schemas.comparison import FileDeltaItem
from app.services.comparison_file_notes import describe_file_signal_changes


def compare_file_signals(from_files: list[dict], to_files: list[dict]) -> tuple[list[FileDeltaItem], list[FileDeltaItem]]:
    from_map = {f["path"]: f for f in from_files if "path" in f}
    to_map = {f["path"]: f for f in to_files if "path" in f}
    all_paths = set(from_map.keys()) | set(to_map.keys())

    risen: list[FileDeltaItem] = []
    fell: list[FileDeltaItem] = []

    for path in all_paths:
        fb = from_map.get(path)
        fa = to_map.get(path)
        status = "modified" if (fb and fa) else ("added" if fa else "removed")

        risk_b = float((fb or {}).get("fix_priority_score", (fb or {}).get("intrinsic_risk", 0.0)))
        risk_a = float((fa or {}).get("fix_priority_score", (fa or {}).get("intrinsic_risk", 0.0)))
        delta = round(risk_a - risk_b, 1)
        if delta == 0.0:
            continue

        comp_b, comp_a = int((fb or {}).get("complexity", 0)), int((fa or {}).get("complexity", 0))
        comm_b, comm_a = int((fb or {}).get("commit_count", 0)), int((fa or {}).get("commit_count", 0))
        bug_b, bug_a = int((fb or {}).get("bug_fix_count", 0)), int((fa or {}).get("bug_fix_count", 0))
        test_b, test_a = bool((fb or {}).get("has_test", False)), bool((fa or {}).get("has_test", False))
        own_b, own_a = float((fb or {}).get("top_owner_share", 0.0)), float((fa or {}).get("top_owner_share", 0.0))

        changes = describe_file_signal_changes(
            status, delta, comp_b, comp_a, comm_b, comm_a, bug_b, bug_a, test_b, test_a, own_b, own_a
        )
        item = FileDeltaItem(
            path=path,
            risk_before=round(risk_b, 1),
            risk_after=round(risk_a, 1),
            risk_delta=delta,
            complexity_before=comp_b,
            complexity_after=comp_a,
            commits_before=comm_b,
            commits_after=comm_a,
            bug_fixes_before=bug_b,
            bug_fixes_after=bug_a,
            has_test_before=test_b,
            has_test_after=test_a,
            top_owner_share_before=round(own_b, 1),
            top_owner_share_after=round(own_a, 1),
            signal_changes=changes,
            status=status,
        )
        (risen if delta > 0 else fell).append(item)

    risen.sort(key=lambda x: x.risk_delta, reverse=True)
    fell.sort(key=lambda x: x.risk_delta)
    return risen[:5], fell[:5]
