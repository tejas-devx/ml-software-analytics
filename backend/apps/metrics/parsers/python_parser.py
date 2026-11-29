import ast
import re

class PythonParseError(Exception):
    """Raised when Python AST parsing fails on a malformed source file."""


def compute_python_sloc(source_text):
    """Calculate source lines of code excluding blank lines and comments."""
    # Remove single line comments and docstrings
    lines = source_text.splitlines()
    sloc = 0
    in_multiline_string = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            continue
        if stripped.startswith('"""') or stripped.startswith("'''"):
            if stripped.count('"""') == 2 or stripped.count("'''") == 2:
                continue  # Single-line docstring
            in_multiline_string = not in_multiline_string
            continue
        if in_multiline_string:
            if '"""' in stripped or "'''" in stripped:
                in_multiline_string = False
            continue
        sloc += 1
    return sloc


def calculate_python_routine_cc(node):
    """Calculate McCabe cyclomatic complexity for a Python function or method without double counting."""
    cc = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor, ast.ExceptHandler, ast.IfExp)):
            cc += 1
        elif isinstance(child, ast.BoolOp):
            cc += len(child.values) - 1
    return cc


def parse_python_source(source_text, relative_path=""):
    """Parse Python source code and extract class-level and module-level metrics."""
    try:
        tree = ast.parse(source_text)
    except SyntaxError as exc:
        raise PythonParseError(f"Syntax error at line {exc.lineno}: {exc.msg}")
    except Exception as exc:
        raise PythonParseError(f"Failed to parse Python source: {str(exc)}")

    total_physical_lines = len([line for line in source_text.splitlines() if line.strip()])
    total_sloc = compute_python_sloc(source_text)

    # Top-level imports count
    import_count = 0
    for node in tree.body:
        if isinstance(node, ast.Import):
            import_count += len(node.names)
        elif isinstance(node, ast.ImportFrom):
            import_count += len(node.names)

    modules_found = []
    classes_in_file = 0
    top_functions_in_file = 0

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes_in_file += 1
            class_name = node.name
            qualified_name = f"{relative_path}:{class_name}" if relative_path else class_name

            # Methods and routines
            methods = [
                n for n in node.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            total_methods = len(methods)

            # Instance attributes found in __init__
            fields = set()
            for m in methods:
                if m.name == "__init__":
                    for child in ast.walk(m):
                        if (
                            isinstance(child, ast.Attribute)
                            and isinstance(child.value, ast.Name)
                            and child.value.id == "self"
                        ):
                            fields.add(child.attr)

            # Cyclomatic complexity across methods
            cc_values = [calculate_python_routine_cc(m) for m in methods]
            max_cc = float(max(cc_values)) if cc_values else 1.0
            avg_cc = float(round(sum(cc_values) / len(cc_values), 2)) if cc_values else 1.0

            # Approximate class lines of code
            class_loc = getattr(node, "end_lineno", node.lineno) - node.lineno + 1

            modules_found.append({
                "name": class_name,
                "qualified_name": qualified_name,
                "module_type": "class",
                "metrics": {
                    "python_loc": float(class_loc),
                    "python_sloc": float(class_loc),
                    "python_methods": float(total_methods),
                    "python_fields": float(len(fields)),
                    "python_max_cc": max_cc,
                    "python_avg_cc": avg_cc,
                    "python_imports": float(import_count),
                }
            })

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            top_functions_in_file += 1

    # Also register file-level module record
    file_module_name = relative_path if relative_path else "main.py"
    file_cc_values = [
        calculate_python_routine_cc(n)
        for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    file_max_cc = float(max(file_cc_values)) if file_cc_values else 1.0
    file_avg_cc = float(round(sum(file_cc_values) / len(file_cc_values), 2)) if file_cc_values else 1.0

    modules_found.append({
        "name": file_module_name,
        "qualified_name": file_module_name,
        "module_type": "file",
        "metrics": {
            "python_loc": float(total_physical_lines),
            "python_sloc": float(total_sloc),
            "python_classes": float(classes_in_file),
            "python_functions": float(top_functions_in_file),
            "python_max_cc": file_max_cc,
            "python_avg_cc": file_avg_cc,
            "python_imports": float(import_count),
        }
    })

    return modules_found
