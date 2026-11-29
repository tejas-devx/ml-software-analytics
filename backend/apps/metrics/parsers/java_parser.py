import os
import re
import javalang

class JavaParseError(Exception):
    """Raised when Java AST parsing fails on a malformed source file."""


PRIMITIVE_TYPES = {
    "int", "long", "boolean", "double", "float", "byte", "short", "char", "void",
    "String", "Integer", "Long", "Boolean", "Double", "Float", "Byte", "Short", "Character", "Object",
}


def compute_java_sloc(source_text):
    """Calculate source lines of code (SLOC) excluding blank lines and comments."""
    # Remove multi-line comments
    cleaned = re.sub(r"/\*.*?\*/", "", source_text, flags=re.DOTALL)
    lines = cleaned.splitlines()
    sloc = 0
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("//"):
            sloc += 1
    return sloc


def calculate_java_method_cc(method_node):
    """Calculate McCabe cyclomatic complexity for a Java method or constructor without double-counting."""
    cc = 1
    for path, node in method_node:
        if not isinstance(node, javalang.tree.Node):
            continue
        node_type = type(node).__name__
        if node_type in ("IfStatement", "ForStatement", "WhileStatement", "DoStatement", "CatchClause", "TernaryExpression"):
            cc += 1
        elif node_type == "SwitchStatementCase":
            # Only count case labels, skip default label
            if getattr(node, "case", None) is not None and len(node.case) > 0:
                cc += 1
        elif node_type == "BinaryOperation" and getattr(node, "operator", "") in ("&&", "||"):
            cc += 1
    return cc


def parse_java_source(source_text, relative_path=""):
    """Parse Java source code and extract class-level software engineering metrics."""
    try:
        tree = javalang.parse.parse(source_text)
    except Exception as exc:
        raise JavaParseError(f"Failed to parse Java source: {str(exc)}")

    package_name = tree.package.name if tree.package else ""
    imports = [imp.path for imp in tree.imports] if tree.imports else []
    total_physical_lines = len([line for line in source_text.splitlines() if line.strip()])
    total_sloc = compute_java_sloc(source_text)

    classes_found = []

    for _, class_node in tree.filter(javalang.tree.ClassDeclaration):
        class_name = class_node.name
        qualified_name = f"{package_name}.{class_name}" if package_name else class_name

        # Inheritance Depth (Local)
        extends_name = class_node.extends.name if class_node.extends else None
        dit_local = 1.0 if extends_name and extends_name != "Object" else 0.0

        # Methods and Constructors
        methods = class_node.methods or []
        constructors = class_node.constructors or []
        all_routines = methods + constructors
        total_methods = len(all_routines)

        public_methods = sum(1 for m in all_routines if "public" in (m.modifiers or []))

        # Cyclomatic Complexity
        cc_values = [calculate_java_method_cc(m) for m in all_routines]
        max_cc = float(max(cc_values)) if cc_values else 1.0
        avg_cc = float(round(sum(cc_values) / len(cc_values), 2)) if cc_values else 1.0

        # Fields and Encapsulation (DAM, MOA)
        fields = class_node.fields or []
        total_fields = sum(len(f.declarators) for f in fields)
        private_protected_fields = 0
        moa_user_types = 0

        for f in fields:
            mods = f.modifiers or []
            is_priv_prot = "private" in mods or "protected" in mods
            field_type = getattr(f.type, "name", "")
            is_user_type = field_type and field_type not in PRIMITIVE_TYPES

            for _ in f.declarators:
                if is_priv_prot:
                    private_protected_fields += 1
                if is_user_type:
                    moa_user_types += 1

        dam = round(private_protected_fields / total_fields, 4) if total_fields > 0 else 1.0
        moa = float(moa_user_types)

        # Average Method Complexity (amc: size per method)
        amc = round(total_sloc / total_methods, 2) if total_methods > 0 else 0.0

        # Coupling Approximation (cbo_approx): Unique referenced types in imports and fields
        referenced_types = set(imports)
        for f in fields:
            ft = getattr(f.type, "name", None)
            if ft and ft not in PRIMITIVE_TYPES:
                referenced_types.add(ft)
        cbo_approx = float(len(referenced_types))

        classes_found.append({
            "name": class_name,
            "qualified_name": qualified_name,
            "extends": extends_name,
            "metrics": {
                "loc": float(total_physical_lines),
                "sloc": float(total_sloc),
                "npm": float(public_methods),
                "methods": float(total_methods),
                "max_cc": max_cc,
                "avg_cc": avg_cc,
                "amc": amc,
                "cbo_approx": cbo_approx,
                "dam": dam,
                "moa": moa,
                "dit_local": dit_local,
            }
        })

    return classes_found
