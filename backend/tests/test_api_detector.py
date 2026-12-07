from pathlib import Path
from app.contract_analysis.api_detector import APIDetector


def test_api_detector_scans_fastapi_and_express_endpoints(tmp_path: Path):
    py_api = tmp_path / "routes.py"
    py_api.write_text('@router.get("/items")\ndef list_items():\n    return []\n', encoding="utf-8")
    js_api = tmp_path / "server.js"
    js_api.write_text('app.post("/orders", (req, res) => res.sendStatus(201));\n', encoding="utf-8")

    endpoints = APIDetector.scan_repository_endpoints(
        str(tmp_path),
        [{"path": "routes.py"}, {"path": "server.js"}],
    )
    keys = {(e["method"], e["path"]) for e in endpoints}
    assert ("GET", "/items") in keys
    assert ("POST", "/orders") in keys
