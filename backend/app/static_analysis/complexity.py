import re

class ComplexityCalculator:
    """Calculates approximate cyclomatic complexity and structural metrics."""

    DECISION_KEYWORDS = re.compile(
        r"\b(if|elif|else if|for|while|case|catch|except|&&|\|\||\?)\b"
    )

    @staticmethod
    def calculate_file_complexity(content: str, language: str) -> dict:
        lines = content.splitlines()
        loc = len([l for l in lines if l.strip() and not l.strip().startswith(("#", "//", "/*", "*"))])
        
        # Branching keyword occurrences
        matches = ComplexityCalculator.DECISION_KEYWORDS.findall(content)
        cyclomatic = 1 + len(matches)

        # Approximate Halstead volume indicator
        words = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", content)
        unique_words = len(set(words))
        total_words = len(words)

        # Technical debt indicator score (0 - 100) based on complexity density
        density = (cyclomatic / max(loc, 1)) * 100
        debt_score = min(100.0, round((cyclomatic * 0.4) + (density * 1.5), 1))

        return {
            "loc": loc,
            "cyclomatic_complexity": cyclomatic,
            "complexity_density": round(density, 2),
            "unique_tokens": unique_words,
            "total_tokens": total_words,
            "technical_debt_score": debt_score
        }
