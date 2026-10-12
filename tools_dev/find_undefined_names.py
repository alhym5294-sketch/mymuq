"""Report module-level names a file uses but never defines or imports.

Used to catch helpers that the cleanup scripts deleted while their call sites
stayed behind (those fail at import time with NameError, or worse, at request
time). Pass file paths; prints "name<TAB>lineno".
"""
import ast
import builtins
import sys

KNOWN_DJANGO_BUILTINS = set(dir(builtins))


def defined_and_used(path):
    src = open(path, encoding="utf8", errors="ignore").read()
    tree = ast.parse(src)
    defined = set()
    for node in tree.body:
        targets = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            targets = [node.name]
        elif isinstance(node, (ast.Assign, ast.AugAssign)):
            targets = [t.id for t in (node.targets if isinstance(node, ast.Assign) else [node.target])
                       if isinstance(t, ast.Name)]
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            targets = [(a.asname or a.name.split(".")[0]) for a in node.names]
        elif isinstance(node, ast.Try):
            targets = []
            for sub in ast.walk(node):
                if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    targets.append(sub.name)
                elif isinstance(sub, (ast.Import, ast.ImportFrom)):
                    targets += [(a.asname or a.name.split(".")[0]) for a in sub.names]
                elif isinstance(sub, ast.Assign):
                    targets += [t.id for t in sub.targets if isinstance(t, ast.Name)]
        elif isinstance(node, (ast.For, ast.With)):
            targets = []
        for name in targets:
            defined.add(name)
    # names defined inside comprehensions/walrus at module level are ignored here
    local_scoped = set()
    for fn in [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for sub in ast.walk(fn):
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store):
                local_scoped.add(sub.id)

    used = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used.setdefault(node.id, node.lineno)
    return {n: ln for n, ln in used.items()
            if n not in defined and n not in local_scoped and n not in KNOWN_DJANGO_BUILTINS}


def main():
    for path in sys.argv[1:]:
        missing = defined_and_used(path)
        # module-level helper names that exist in the same package elsewhere
        for name, lineno in sorted(missing.items(), key=lambda kv: kv[1]):
            print(f"{path}\t{lineno}\t{name}")


if __name__ == "__main__":
    main()
