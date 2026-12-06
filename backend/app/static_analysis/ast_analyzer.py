import ast
import re
from pathlib import Path
from app.static_analysis.complexity import ComplexityCalculator

class ASTAnalyzer:
    """Performs static syntax and AST analysis across supported languages."""

    @staticmethod
    def analyze_python_file(content: str, filepath: str) -> dict:
        imports = []
        functions = []
        classes = []
        calls = []

        try:
            tree = ast.parse(content, filename=filepath)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        imports.append(f"{module}.{alias.name}" if module else alias.name)
                elif isinstance(node, ast.FunctionDef) or isinstance(node, getattr(ast, "AsyncFunctionDef", ast.FunctionDef)):
                    functions.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        calls.append(node.func.id)
                    elif isinstance(node.func, ast.Attribute):
                        calls.append(node.func.attr)
        except Exception:
            # Fallback to regex if syntax error or invalid python version
            imports = re.findall(r"^(?:from|import)\s+([\w.]+)", content, re.MULTILINE)
            functions = re.findall(r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", content)
            classes = re.findall(r"class\s+([A-Za-z_][A-Za-z0-9_]*)\s*[:\(]", content)

        comp = ComplexityCalculator.calculate_file_complexity(content, "Python")

        return {
            "functions": list(set(functions)),
            "classes": list(set(classes)),
            "imports": list(set(imports)),
            "calls_count": len(calls),
            **comp
        }

    @staticmethod
    def analyze_javascript_file(content: str, filepath: str) -> dict:
        imports = []
        # ES6 imports
        es6 = re.findall(r"import\s+(?:[\w*\s{},]*\s+from\s+)?['\"]([^'\"]+)['\"]", content)
        imports.extend(es6)
        # CommonJS require
        cjs = re.findall(r"require\s*\(\s*['\"]([^'\"]+)['\"]\s*\)", content)
        imports.extend(cjs)

        # Functions & classes
        functions = re.findall(r"(?:function\s+([A-Za-z_]\w*)|const\s+([A-Za-z_]\w*)\s*=\s*(?:async\s*)?\([^)]*\)\s*=>)", content)
        flattened_funcs = [f[0] or f[1] for f in functions if f[0] or f[1]]
        classes = re.findall(r"class\s+([A-Za-z_]\w*)", content)

        comp = ComplexityCalculator.calculate_file_complexity(content, "JavaScript")

        return {
            "functions": list(set(flattened_funcs)),
            "classes": list(set(classes)),
            "imports": list(set(imports)),
            "calls_count": len(re.findall(r"\b[A-Za-z_]\w*\s*\(", content)),
            **comp
        }

    @staticmethod
    def analyze_generic_file(content: str, language: str) -> dict:
        comp = ComplexityCalculator.calculate_file_complexity(content, language)
        imports = re.findall(r"(?:import|include|use|require)\s+['\"]?([\w./]+)['\"]?", content)
        functions = re.findall(r"(?:func|fn|def|function|void|int|string)\s+([A-Za-z_]\w*)\s*\(", content)
        classes = re.findall(r"(?:class|struct|interface|type)\s+([A-Za-z_]\w*)", content)
        return {
            "functions": list(set(functions)),
            "classes": list(set(classes)),
            "imports": list(set(imports)),
            "calls_count": 0,
            **comp
        }

    @classmethod
    def analyze_file(cls, filepath: Path, rel_path: str, language: str) -> dict:
        try:
            from app.config import settings
            if filepath.is_symlink() or not filepath.is_file():
                return {"loc": 0, "cyclomatic_complexity": 1, "imports": [], "functions": [], "classes": []}
            if filepath.stat().st_size > settings.MAX_FILE_SIZE_BYTES:
                return {"loc": 0, "cyclomatic_complexity": 1, "imports": [], "functions": [], "classes": []}
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception:
            return {"loc": 0, "cyclomatic_complexity": 1, "imports": [], "functions": [], "classes": []}

        if language == "Python":
            res = cls.analyze_python_file(content, str(filepath))
        elif language in ("JavaScript", "TypeScript"):
            res = cls.analyze_javascript_file(content, str(filepath))
        else:
            res = cls.analyze_generic_file(content, language)

        res["path"] = rel_path
        res["language"] = language
        return res
