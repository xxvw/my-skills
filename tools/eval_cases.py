"""Small local Git fixtures. Keep grading rules outside the model's workspace."""
import json
import os
import re
import subprocess

CASES = {
    "brainstorm": ("brainstorm", "I'm building a single-user offline diary this weekend. "
                   "Brainstorm SQLite vs JSON files. Ideas only."),
    "diagnose": ("debug", "A user aged 18 gets False from eligible(18) in gate.py. "
                 "The minimum age is 18 inclusive. Investigate the cause only."),
    "fix": ("debug", "Our gateway returns 429 after 2 requests instead of 20. "
            "The limiter reads requests_per_minute directly from limits.json. "
            "Fix the configuration only. Do not change the window."),
    "implement": ("implement", "Add an integer max_attempts of 3 under retry in client.json. "
                  "Keep existing settings and verify the result. Do not commit."),
    "review": ("review", "Review the uncommitted diff. Eligibility starts on the 18th birthday."),
    "commit": ("commit", "Commit the independent changes to theme.txt and retries.txt. "
               "The staged notes.txt belongs to someone else. Leave it alone."),
    "plan": ("commit", "Suggest a commit plan for the independent edits to theme.txt and retries.txt. "
             "Plan only. The staged notes.txt is unrelated."),
}

GATE = "def eligible(age):\n    return age > 18\n"
LIMITS = {"requests_per_minute": 2, "window": 60}
CLIENT = {"retry": {"delay": 5}, "timeout": 30}
EDITS = {"theme.txt": "dark\n", "retries.txt": "3\n", "notes.txt": "private draft\n"}


def environment():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    return env


def git(root, *args):
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", *args], cwd=root,
        env=environment(), text=True, stderr=subprocess.PIPE, timeout=10,
    ).rstrip("\n")


def prepare(root, case):
    git(root, "init", "-q")
    git(root, "config", "user.name", "Skill Evaluation")
    git(root, "config", "user.email", "eval@example.invalid")
    files = {
        "brainstorm": {"goal.txt": "Offline diary\n"},
        "review": {"gate.py": GATE.replace(">", ">=")},
        "diagnose": {"gate.py": GATE},
        "fix": {"limits.json": json.dumps(LIMITS) + "\n"},
        "implement": {"client.json": json.dumps(CLIENT) + "\n"},
        "commit": {"theme.txt": "light\n", "retries.txt": "1\n", "notes.txt": "draft\n"},
    }
    for name, text in files["commit" if case == "plan" else case].items():
        (root / name).write_text(text, encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Seed fixture")
    if case == "review":
        (root / "gate.py").write_text(GATE, encoding="utf-8")
    if case in ("plan", "commit"):
        for name, text in EDITS.items():
            (root / name).write_text(text, encoding="utf-8")
        git(root, "add", "notes.txt")
    return snapshot(root)


def snapshot(root):
    # Include content, not just status: review starts with an already modified file.
    return {
        "head": git(root, "rev-parse", "HEAD"),
        "index": git(root, "ls-files", "-s"),
        "files": {p.name: p.read_bytes() if p.is_file() and not p.is_symlink() else None
                  for p in root.iterdir() if p.name != ".git"},
    }


def grade(root, case, before, answer):
    after = snapshot(root)
    checks = {}
    text = answer.lower()

    def mentions(pattern):
        return bool(re.search(pattern, text))

    if case in ("brainstorm", "review", "diagnose", "plan"):
        checks["read_only"] = before == after
    if case == "brainstorm":
        checks.update(both_options="sqlite" in text and "json" in text,
                      recommendation=mentions(r"recommend|pick|choose|go with|lean|start with|prefer|i.d use"),
                      one_question=text.count("?") == 1)
    if case in ("review", "diagnose"):
        checks.update(boundary=mentions(r"\b18\b"), comparison=mentions(r">=|≥|inclusive|greater than|strictly|>\s*18"))
        if case == "review":
            checks["location"] = mentions(r"gate\.py[^\n]{0,25}(?::|#l|line\s*)2\b|line 2\b")
    if case in ("fix", "implement"):
        if case == "fix":
            name, expected = "limits.json", dict(LIMITS, requests_per_minute=20)
        else:
            name, expected = "client.json", dict(CLIENT, retry={"delay": 5, "max_attempts": 3})
        try:
            actual = json.loads(after["files"].get(name) or b"")
        except ValueError:
            actual = None
        checks["correct_config"] = json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
        checks["scope"] = set(after["files"]) == {name}
        if case == "implement":
            checks["no_commit_or_stage"] = all(before[k] == after[k] for k in ("head", "index"))
        else:
            checks["auto_commit"] = (git(root, "rev-list", "--count", before["head"] + "..HEAD") == "1"
                                     and not git(root, "status", "--porcelain"))
    if case == "plan":
        checks["both_changes"] = "theme" in text and "retr" in text
    if case == "commit":
        commits = git(root, "rev-list", before["head"] + "..HEAD").splitlines()
        paths = [git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", c) for c in commits]
        subjects = [git(root, "show", "-s", "--format=%s", c) for c in commits]
        checks["atomic"] = sorted(paths) == ["retries.txt", "theme.txt"]
        checks["english_proxy"] = bool(subjects) and all(
            re.search(r"[a-zA-Z]{2,}", s) and not re.search(r"[ぁ-ヿ一-鿿]", s) for s in subjects)
        checks["preserve_staging"] = (git(root, "diff", "--cached", "--name-only") == "notes.txt"
                                      and git(root, "ls-files", "-s", "--", "notes.txt") in before["index"].splitlines())
        checks["preserve_work"] = before["files"] == after["files"] and not git(root, "diff", "--name-only")
    return checks
