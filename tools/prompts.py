"""Prompt inputs shared by the token counter and behavioral evaluations."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "template"
# Freeze the control independently of future edits to template/AGENTS.md.
PLAIN_AGENTS = """Edits: preserve unrelated work. Run relevant checks. Report failures/skips.
After each completed task with changes, automatically use $commit for that task’s changes only, unless the user opts out.
Push the current branch after each commit unless the user opts out. Use its upstream or set origin/<current-branch> as upstream if origin exists. Report missing remotes or push failures. Never force-push.
"""
# Same instructions in prose. Keep names and discovery descriptions identical.
PLAIN = {
    "brainstorm": """Identify the goal and constraints. Compare distinct options using the same criteria.
Report tradeoffs, your recommendation, why and what would change it.
For brainstorming alone, stay read-only and ask one decisive follow-up question.
""",
    "implement": """Identify acceptance criteria and non-goals. Trace callers and find the closest precedent.
Make the smallest compatible change. Test the acceptance criteria and a boundary case.
Report the behavior, verification results and remaining gaps.
""",
    "commit": """Inspect Git status, staged and unstaged changes and untracked files. Preserve unrelated staged and working changes.
Split the requested scope into the smallest independently revertible commits, one intent each. Keep builds green and put dependencies first.
Use English imperative subjects and optional English bodies. Unless planning only or the user opts out of committing, stage each unit's hunks alone, verify the staged diff, check and commit.
Follow AGENTS.md after each commit to push. Report subjects, any commit hashes and remaining changes.
""",
    "debug": """Compare expected and actual behavior. Minimize the reproduction, isolate the first divergence and test the suspected cause.
If you can't reproduce it, trace the evidence and flag uncertainty.
If asked to fix it, get a failing regression check, fix the cause, rerun and check adjacent cases.
Report evidence, cause and verification gaps.
""",
    "review": """Stay read-only unless asked to edit. Compare the diff with acceptance criteria. Trace affected callers and failure paths.
Report introduced defects by severity with file, line, trigger, impact and fix.
If none, say so and note coverage gaps.
""",
}


def load_prompts(baseline=None):
    """Return paired (project guidance, active skill) strings by skill name."""
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    control = (baseline / "AGENTS.md").read_text(encoding="utf-8") if baseline else PLAIN_AGENTS
    pairs = {}
    for path in sorted((ROOT / ".agents/skills").glob("*/SKILL.md")):
        name = path.parent.name
        text = path.read_text(encoding="utf-8")
        header, sep, _ = text.partition("\n---\n")
        if not sep:
            raise ValueError(f"Missing frontmatter in {path}")
        if baseline:
            before = (baseline / path.relative_to(ROOT)).read_text(encoding="utf-8")
        elif name in PLAIN:
            before = header + sep + "\n" + PLAIN[name]
        else:
            raise ValueError(f"Missing prose for {name} in tools/prompts.py")
        pairs[name] = {"before": (control, before), "dsl": (agents, text)}
    if not pairs or (not baseline and pairs.keys() != PLAIN.keys()):
        raise ValueError("Check template skills against tools/prompts.py")
    return pairs
