from __future__ import annotations

import ast
from pathlib import Path

FORBIDDEN = {"imshow", "namedWindow", "waitKey", "startWindowThread", "destroyAllWindows"}


def _src_root() -> Path:
    return Path(__file__).resolve().parents[2] / "src" / "neonboard"


def test_no_cv2_windowing_calls_in_src() -> None:
    offenders: list[str] = []
    for py_file in _src_root().rglob("*.py"):
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN:
                value = node.value
                if isinstance(value, ast.Name) and value.id == "cv2":
                    offenders.append(f"{py_file}: cv2.{node.attr}")
    assert offenders == [], "stray cv2 windowing calls: " + ", ".join(offenders)
