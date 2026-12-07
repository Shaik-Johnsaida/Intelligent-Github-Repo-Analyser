import ast
import re


def walk_python_tree(tree: ast.AST) -> tuple[list[str], list[str], list[str], list[str]]:
    imports: list[str] = []
    functions: list[str] = []
    classes: list[str] = []
    calls: list[str] = []
    async_def = getattr(ast, "AsyncFunctionDef", ast.FunctionDef)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.extend(f"{module}.{alias.name}" if module else alias.name for alias in node.names)
        elif isinstance(node, (ast.FunctionDef, async_def)):
            functions.append(node.name)
        elif isinstance(node, ast.ClassDef):
            classes.append(node.name)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                calls.append(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                calls.append(node.func.attr)

    return imports, functions, classes, calls


def regex_python_fallback(content: str) -> tuple[list[str], list[str], list[str]]:
    imports = re.findall(r"^(?:from|import)\s+([\w.]+)", content, re.MULTILINE)
    functions = re.findall(r"def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", content)
    classes = re.findall(r"class\s+([A-Za-z_][A-Za-z0-9_]*)\s*[:\(]", content)
    return imports, functions, classes
