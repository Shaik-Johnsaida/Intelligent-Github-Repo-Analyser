from app.schemas.comparison import FixPriorityChanges, FixPriorityDeltaItem


def compare_fix_priorities(from_items: list[dict], to_items: list[dict]) -> FixPriorityChanges:
    from_map = {it["target_path"]: it for it in from_items if "target_path" in it}
    to_map = {it["target_path"]: it for it in to_items if "target_path" in it}

    resolved: list[FixPriorityDeltaItem] = []
    new_items: list[FixPriorityDeltaItem] = []
    still_open: list[FixPriorityDeltaItem] = []

    for path, fb in from_map.items():
        rb = float(fb.get("risk_score", 0.0))
        if path not in to_map:
            resolved.append(FixPriorityDeltaItem(
                target_path=path, priority_before=fb.get("priority"), priority_after=None,
                risk_before=rb, risk_after=None, risk_delta=round(-rb, 1), change_type="resolved",
            ))
            continue

        fa = to_map[path]
        ra = float(fa.get("risk_score", 0.0))
        diff = round(ra - rb, 1)
        bucket, change_type = (resolved, "resolved") if diff <= -10.0 else (still_open, "still_open")
        bucket.append(FixPriorityDeltaItem(
            target_path=path, priority_before=fb.get("priority"), priority_after=fa.get("priority"),
            risk_before=rb, risk_after=ra, risk_delta=diff, change_type=change_type,
        ))

    for path, fa in to_map.items():
        if path not in from_map:
            ra = float(fa.get("risk_score", 0.0))
            new_items.append(FixPriorityDeltaItem(
                target_path=path, priority_before=None, priority_after=fa.get("priority"),
                risk_before=None, risk_after=ra, risk_delta=ra, change_type="new",
            ))

    resolved.sort(key=lambda x: x.risk_delta or 0.0)
    new_items.sort(key=lambda x: x.risk_after or 0.0, reverse=True)
    still_open.sort(key=lambda x: x.risk_after or 0.0, reverse=True)
    return FixPriorityChanges(resolved=resolved, new=new_items, still_open=still_open)
