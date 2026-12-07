from app.schemas.comparison import ContractFindingChanges, ContractFindingSummary


def _contract_sig(c: dict) -> tuple[str, str, str, str]:
    return (
        str(c.get("finding_type", "")),
        str(c.get("artifact_a", "")),
        str(c.get("artifact_b", "")),
        str(c.get("message", "")),
    )


def _to_contract_summary(c: dict) -> ContractFindingSummary:
    return ContractFindingSummary(
        finding_type=c.get("finding_type", ""),
        severity=c.get("severity", "MEDIUM"),
        artifact_a=c.get("artifact_a", ""),
        artifact_b=c.get("artifact_b", ""),
        message=c.get("message", ""),
    )


def compare_contracts(from_contracts: list[dict], to_contracts: list[dict]) -> ContractFindingChanges:
    from_map = {_contract_sig(c): c for c in from_contracts}
    to_map = {_contract_sig(c): c for c in to_contracts}
    resolved = [_to_contract_summary(c) for k, c in from_map.items() if k not in to_map]
    newly_introduced = [_to_contract_summary(c) for k, c in to_map.items() if k not in from_map]
    return ContractFindingChanges(resolved=resolved, newly_introduced=newly_introduced)
