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


    class CodeAnalyzer(ast.NodeVisitor):

        def visit_FunctionDef(self, node):

            # Check long functions
            if len(node.body) > 10:
                issues.append(
                    {
                        "type": "complex_function",
                        "line": node.lineno,
                        "message": f"Function '{node.name}' is too long"
                    }
                )


            # Check missing docstring
            if ast.get_docstring(node) is None:
                issues.append(
                    {
                        "type": "missing_docstring",
                        "line": node.lineno,
                        "message": f"Function '{node.name}' has no documentation"
                    }
                )


            self.generic_visit(node)


        def visit_ExceptHandler(self, node):

            # Detect bare except
            if node.type is None:

                issues.append(
                    {
                        "type": "bad_exception_handling",
                        "line": node.lineno,
                        "message": "Avoid using bare except blocks"
                    }
                )


            self.generic_visit(node)


        def visit_Assign(self, node):

            # Track assigned variables
            for target in node.targets:

                if isinstance(target, ast.Name):

                    variable_name = target.id

                    used = False

                    for child in ast.walk(tree):

                        if (
                            isinstance(child, ast.Name)
                            and child.id == variable_name
                            and isinstance(child.ctx, ast.Load)
                        ):
                            used = True


                    if not used:

                        issues.append(
                            {
                                "type": "unused_variable",
                                "line": node.lineno,
                                "message": f"Variable '{variable_name}' is assigned but never used"
                            }
                        )


            self.generic_visit(node)


    analyzer = CodeAnalyzer()
    analyzer.visit(tree)


    return issues