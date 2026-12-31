"""Compare the shipped prompts with a plain English rendering (requires tiktoken)."""
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parents[1] / "template"
ENC = tiktoken.get_encoding("o200k_base")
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


def count(text):
    return len(ENC.encode(text))


def show(label, plain, dsl):
    print(f"{label:16} {plain:5} {dsl:5} {(plain-dsl)/plain:7.1%}")


def main():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    common = agents[agents.index("Edits:"):]
    skills = {p.parent.name: p.read_text(encoding="utf-8")
              for p in (ROOT / ".agents/skills").glob("*/SKILL.md")}
    if skills.keys() != PLAIN.keys():
        raise SystemExit("Update PLAIN to cover the current skills.")
    print(f"{ENC.name:16} plain   DSL savings")
    show("AGENTS.md", count(common), count(agents))
    plain_files = {}
    headers = {}
    for name, text in sorted(skills.items()):
        headers[name] = text.split("\n---\n", 1)[0] + "\n---\n"
        plain_files[name] = headers[name] + "\n" + PLAIN[name]
        show(name, count(plain_files[name]), count(text))
    show("all files", count(common) + sum(map(count, plain_files.values())),
         count(agents) + sum(map(count, skills.values())))
    print("\nAGENTS.md + all headers + one body (estimate)")
    for name in sorted(skills):
        other = sum(count(header) for key, header in headers.items() if key != name)
        show(name, count(common) + other + count(plain_files[name]),
             count(agents) + other + count(skills[name]))


if __name__ == "__main__":
    main()
