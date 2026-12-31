"""Check the template's B2 call syntax without executing the DSL."""
import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "template/.agents/skills"


def check(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        op = node.func.id
        minimum = 2 if op == "when" else 1
        if node.keywords or len(node.args) < minimum:
            raise ValueError(f"{op} needs at least {minimum} positional argument(s)")
        for arg in node.args:
            check(arg)
    elif isinstance(node, ast.Name):
        return
    elif isinstance(node, ast.Constant) and type(node.value) is int:
        return
    else:
        raise ValueError("expected a call, identifier or integer")


def validate(path):
    header, sep, body = path.read_text(encoding="utf-8").partition("\n---\n")
    if not sep or not header.startswith("---\n") or not body.strip():
        raise ValueError(f"{path}: missing frontmatter or body")
    for n, line in enumerate(body.splitlines(), header.count("\n") + 3):
        if not line.strip():
            continue
        try:
            if not re.fullmatch(r"[A-Za-z0-9_,()]+", line):
                raise ValueError("use a single compact call without spaces")
            node = ast.parse(line, mode="eval").body
            if not isinstance(node, ast.Call):
                raise ValueError("expected a top-level call")
            check(node)
        except (SyntaxError, ValueError) as exc:
            raise ValueError(f"{path}:{n}: {exc}") from exc


if __name__ == "__main__":
    paths = sorted(ROOT.glob("*/SKILL.md"))
    if not paths:
        raise SystemExit("No skills found")
    for path in paths:
        try:
            validate(path)
        except ValueError as exc:
            raise SystemExit(str(exc))
        print(f"OK {path.parent.name}")
