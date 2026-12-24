"""Unit tests for the Python AST static code analyzer."""

from app.schemas.review import Severity
from app.services.analyzer import analyze_python_code


def test_clean_code_has_no_issues() -> None:
    """Well-structured code with docstrings and used imports should pass cleanly."""
    code = '''\
import math


def hypotenuse(a: float, b: float) -> float:
    """Return the hypotenuse length for a right triangle."""
    return math.sqrt(a * a + b * b)
'''
    result = analyze_python_code(code, filename="clean.py")

    assert result.filename == "clean.py"
    assert result.summary.total_issues == 0
    assert result.summary.functions_analyzed == 1
    assert result.issues == []


def test_detects_syntax_error() -> None:
    """Invalid Python syntax should return a single high-severity syntax error."""
    code = "def broken(\n    print('missing closing paren')"
    result = analyze_python_code(code, filename="broken.py")

    assert result.summary.total_issues == 1
    assert result.summary.high == 1
    assert result.summary.functions_analyzed == 0
    issue = result.issues[0]
    assert issue.rule == "syntax_error"
    assert issue.severity == Severity.HIGH
    assert issue.line == 1


def test_detects_unused_imports_and_ignores_used_or_overwritten() -> None:
    """Flag unused imports, ignore used ones, and do not count assignments as usage."""
    code = '''\
import os
import json
import sys


def read_value(raw: str) -> dict:
    """Parse raw JSON text."""
    sys = 123
    return json.loads(raw)
'''
    result = analyze_python_code(code)
    unused = [issue for issue in result.issues if issue.rule == "unused_import"]

    assert len(unused) == 2
    assert unused[0].line == 1
    assert "'os'" in unused[0].message
    assert unused[1].line == 3
    assert "'sys'" in unused[1].message


def test_detects_long_function() -> None:
    """Functions exceeding max_function_lines should be flagged."""
    body = "\n".join(f"    total += {i}" for i in range(12))
    code = (
        f"def add_numbers() -> int:\n"
        f'    """Add numbers."""\n'
        f"    total = 0\n"
        f"{body}\n"
        f"    return total\n"
    )
    result = analyze_python_code(code, max_function_lines=10)
    long_issues = [issue for issue in result.issues if issue.rule == "long_function"]

    assert len(long_issues) == 1
    assert long_issues[0].severity == Severity.MEDIUM
    assert long_issues[0].line == 1
    assert "16 lines long" in long_issues[0].message


def test_detects_missing_docstrings_for_class_and_function() -> None:
    """Both classes and functions without docstrings should be flagged."""
    code = '''\
class Report:
    def generate(self) -> str:
        return "ok"
'''
    result = analyze_python_code(code)
    doc_issues = [issue for issue in result.issues if issue.rule == "missing_docstring"]

    assert len(doc_issues) == 2
    assert [issue.line for issue in doc_issues] == [1, 2]
    assert all(issue.severity == Severity.LOW for issue in doc_issues)


def test_complexity_ignores_nested_function_branches() -> None:
    """Outer function complexity must not double-count branches inside nested helpers."""
    code = '''\
def outer(items: list[int]) -> int:
    """Process items with branching logic."""
    def helper(value: int) -> int:
        """Simple helper with its own branch."""
        if value > 0:
            return value
        return 0

    total = 0
    for item in items:
        if item > 0 and item < 100:
            total += helper(item)
    return total
'''
    flagged = analyze_python_code(code, max_complexity=3)
    complexity_issues = [
        issue for issue in flagged.issues if issue.rule == "high_complexity"
    ]
    assert len(complexity_issues) == 1
    assert complexity_issues[0].line == 1
    assert "complexity 4" in complexity_issues[0].message
    assert complexity_issues[0].severity == Severity.MEDIUM

    # At limit 4, neither outer (4) nor helper (2) should be flagged.
    passing = analyze_python_code(code, max_complexity=4)
    assert all(issue.rule != "high_complexity" for issue in passing.issues)