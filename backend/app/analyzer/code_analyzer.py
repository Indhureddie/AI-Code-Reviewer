import ast


def analyze_code(source_code):

    issues = []

    try:
        tree = ast.parse(source_code)

    except SyntaxError as e:
        return [
            {
                "type": "syntax_error",
                "line": e.lineno,
                "message": str(e)
            }
        ]

    imported_names = set()
    used_names = set()

    for node in ast.walk(tree):

        # Check imports
        if isinstance(node, ast.Import):

            for item in node.names:
                imported_names.add(item.asname or item.name)


        if isinstance(node, ast.ImportFrom):

            for item in node.names:
                imported_names.add(item.asname or item.name)


        # Track used names
        if isinstance(node, ast.Name):

            used_names.add(node.id)


        # Check functions
        if isinstance(node, ast.FunctionDef):

            # Long function check
            if len(node.body) > 10:

                issues.append(
                    {
                        "type": "complex_function",
                        "line": node.lineno,
                        "message": f"Function '{node.name}' is too long"
                    }
                )


            # Missing docstring check
            if ast.get_docstring(node) is None:

                issues.append(
                    {
                        "type": "missing_docstring",
                        "line": node.lineno,
                        "message": f"Function '{node.name}' has no docstring"
                    }
                )


        # Check variables
        if isinstance(node, ast.Assign):

            for target in node.targets:

                if isinstance(target, ast.Name):

                    issues.append(
                        {
                            "type": "variable_check",
                            "line": node.lineno,
                            "message": f"Variable '{target.id}' should be reviewed"
                        }
                    )


    # Check unused imports
    for imported in imported_names:

        if imported not in used_names:

            issues.append(
                {
                    "type": "unused_import",
                    "message": f"Import '{imported}' is unused"
                }
            )


    return issues