import ast


def analyze_code(source_code):

    issues = []

    try:
        tree = ast.parse(source_code)

    except SyntaxError as e:
        return [
            {
                "type": "syntax_error",
                "message": str(e)
            }
        ]

    for node in ast.walk(tree):

        # Check functions with too many lines
        if isinstance(node, ast.FunctionDef):

            if len(node.body) > 10:
                issues.append(
                    {
                        "type": "complex_function",
                        "message": f"Function '{node.name}' is too long"
                    }
                )


        # Check variables
        if isinstance(node, ast.Assign):

            for target in node.targets:

                if isinstance(target, ast.Name):

                    issues.append(
                        {
                            "type": "variable_check",
                            "message": f"Variable '{target.id}' should be reviewed"
                        }
                    )


    return issues