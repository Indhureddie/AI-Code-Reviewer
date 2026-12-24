"""Static code analyzer for Python source code using the built-in AST module."""

import ast
from collections.abc import Iterator
from app.schemas.review import (
    CodeIssue,
    ReviewResponse,
    ReviewSummary,
    Severity,
)


def _iter_body_without_nested_scopes(node: ast.AST) -> Iterator[ast.AST]:
    """Yield descendant nodes inside a function without entering nested funcs or classes."""
    for child in ast.iter_child_nodes(node):
        yield child
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        yield from _iter_body_without_nested_scopes(child)


def _calculate_complexity(func_node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Calculate McCabe cyclomatic complexity for a single function.

    Base complexity starts at 1, and each decision point adds to the count.
    Higher numbers mean more branches to read, test, and maintain.
    """
    complexity = 1
    branch_nodes = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)

    for child in _iter_body_without_nested_scopes(func_node):
        if isinstance(child, branch_nodes):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            # Each extra `and` / `or` operand adds one branch
            complexity += len(child.values) - 1
        elif isinstance(child, ast.comprehension):
            # Count each loop and `if` filter inside list/dict/set comprehensions
            complexity += 1 + len(child.ifs)

    return complexity


def _check_unused_imports(tree: ast.AST) -> list[CodeIssue]:
    """Detect imported names that are never read anywhere in the file."""
    imported: list[tuple[str, int]] = []
    used_names: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                # For `import os.path`, Python reads the root name `os`.
                bound_name = alias.asname or alias.name.split(".")[0]
                imported.append((bound_name, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            # Skip compiler directives (`from __future__ import ...`)
            if node.module == "__future__":
                continue
            for alias in node.names:
                # Skip wildcard imports (`from module import *`)
                if alias.name == "*":
                    continue
                bound_name = alias.asname or alias.name
                imported.append((bound_name, node.lineno))
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            # Only count reads (Load), not assignments like `os = 5` (Store).
            used_names.add(node.id)

    issues: list[CodeIssue] = []
    for name, lineno in imported:
        if name not in used_names:
            issues.append(
                CodeIssue(
                    rule="unused_import",
                    severity=Severity.LOW,
                    line=lineno,
                    message=f"'{name}' is imported but never used.",
                    suggestion=f"Remove the unused import '{name}' to keep the module clean.",
                )
            )
    return issues


def _build_summary(
    issues: list[CodeIssue],
    lines_of_code: int,
    functions_analyzed: int,
) -> ReviewSummary:
    """Count issues by severity level."""
    return ReviewSummary(
        total_issues=len(issues),
        high=sum(1 for issue in issues if issue.severity == Severity.HIGH),
        medium=sum(1 for issue in issues if issue.severity == Severity.MEDIUM),
        low=sum(1 for issue in issues if issue.severity == Severity.LOW),
        lines_of_code=lines_of_code,
        functions_analyzed=functions_analyzed,
    )


def analyze_python_code(
    code: str,
    filename: str = "snippet.py",
    max_function_lines: int = 30,
    max_complexity: int = 10,
) -> ReviewResponse:
    """Analyze Python source code and return detected issues with line numbers."""
    lines_of_code = len(code.splitlines())

    # 1. Syntax check (must pass before we can walk the AST)
    try:
        tree = ast.parse(code, filename=filename)
    except SyntaxError as exc:
        issue = CodeIssue(
            rule="syntax_error",
            severity=Severity.HIGH,
            line=exc.lineno or 1,
            column=exc.offset,
            message=f"Syntax error: {exc.msg}.",
            suggestion="Check for missing colons, parentheses, quotes, or incorrect indentation near this line.",
        )
        return ReviewResponse(
            filename=filename,
            summary=_build_summary([issue], lines_of_code=lines_of_code, functions_analyzed=0),
            issues=[issue],
        )

    issues: list[CodeIssue] = []

    # 2. Unused imports
    issues.extend(_check_unused_imports(tree))

    # 3, 4 & 5. Function length, missing docstrings, and cyclomatic complexity
    functions_analyzed = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if ast.get_docstring(node) is None:
                issues.append(
                    CodeIssue(
                        rule="missing_docstring",
                        severity=Severity.LOW,
                        line=node.lineno,
                        message=f"Class '{node.name}' is missing a docstring.",
                        suggestion=f'Add a triple-quoted docstring right below `class {node.name}:` explaining its purpose.',
                    )
                )

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions_analyzed += 1

            # Missing docstring
            if ast.get_docstring(node) is None:
                issues.append(
                    CodeIssue(
                        rule="missing_docstring",
                        severity=Severity.LOW,
                        line=node.lineno,
                        message=f"Function '{node.name}' is missing a docstring.",
                        suggestion=f"Add a concise docstring describing what '{node.name}' does, its arguments, and return value.",
                    )
                )

            # Long function
            func_length = (node.end_lineno or node.lineno) - node.lineno + 1
            if func_length > max_function_lines:
                issues.append(
                    CodeIssue(
                        rule="long_function",
                        severity=Severity.MEDIUM,
                        line=node.lineno,
                        message=(
                            f"Function '{node.name}' is {func_length} lines long "
                            f"(limit: {max_function_lines})."
                        ),
                        suggestion=f"Break '{node.name}' into smaller helper functions with clear single responsibilities.",
                    )
                )

            # Cyclomatic complexity
            complexity = _calculate_complexity(node)
            if complexity > max_complexity:
                severity = (
                    Severity.HIGH
                    if complexity > max_complexity + 5
                    else Severity.MEDIUM
                )
                issues.append(
                    CodeIssue(
                        rule="high_complexity",
                        severity=severity,
                        line=node.lineno,
                        message=(
                            f"Function '{node.name}' has cyclomatic complexity {complexity} "
                            f"(limit: {max_complexity})."
                        ),
                        suggestion="Simplify nested conditionals using early returns, helper functions, or dictionary lookups.",
                    )
                )

    # Sort top-to-bottom by line number so reports read naturally
    issues.sort(key=lambda item: (item.line, item.rule))

    return ReviewResponse(
        filename=filename,
        summary=_build_summary(
            issues,
            lines_of_code=lines_of_code,
            functions_analyzed=functions_analyzed,
        ),
        issues=issues,
    )