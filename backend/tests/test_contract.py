from app.schemas.contract import ContractConsistencyResponse, EvaluationResponse


def test_contract_and_evaluation_schemas_validate_cleanly():
    contract = ContractConsistencyResponse(
        repository_id=1,
        total_findings=1,
        high_severity_count=1,
        findings=[],
    )
    assert contract.total_findings == 1

    evaluation = EvaluationResponse(
        repository_id=1,
        is_experiment_valid=True,
        sample_size=30,
        positive_labels=10,
        negative_labels=20,
        ablation_results=[],
        conclusion="Valid",
    )
    assert evaluation.sample_size == 30
