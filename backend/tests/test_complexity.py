from app.static_analysis.complexity import ComplexityCalculator


def test_complexity_calculator_measures_branches_and_debt():
    simple = ComplexityCalculator.calculate_file_complexity("x = 1\ny = 2\n", "Python")
    complex_code = ComplexityCalculator.calculate_file_complexity(
        "def f(a):\n    if a:\n        for x in a:\n            if x > 0:\n                return x\n    return 0\n",
        "Python",
    )
    assert simple["cyclomatic_complexity"] == 1
    assert complex_code["cyclomatic_complexity"] == 4
    assert complex_code["loc"] >= 5
    assert complex_code["technical_debt_score"] > simple["technical_debt_score"]
