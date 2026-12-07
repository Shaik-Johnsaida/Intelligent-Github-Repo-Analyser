from app.static_analysis.ast_analyzer import ASTAnalyzer


def test_ast_analyzer_python_and_js(tmp_path):
    py_file = tmp_path / "mod.py"
    py_file.write_text("import json\n\nclass Engine:\n    def run(self, n):\n        if n > 0:\n            return json.dumps(n)\n        return ''\n", encoding="utf-8")
    res_py = ASTAnalyzer.analyze_file(py_file, "mod.py", "Python")
    assert "Engine" in res_py["classes"]
    assert "run" in res_py["functions"]
    assert "json" in res_py["imports"]

    js_file = tmp_path / "app.ts"
    js_file.write_text("import { api } from './api';\nexport const load = () => api();\n", encoding="utf-8")
    res_js = ASTAnalyzer.analyze_file(js_file, "app.ts", "TypeScript")
    assert "./api" in res_js["imports"]
    assert "load" in res_js["functions"]
