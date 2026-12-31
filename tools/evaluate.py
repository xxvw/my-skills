"""Paired behavioral checks with fresh, remote-free Codex CLI workspaces."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from eval_cases import CASES, environment, grade, prepare
from eval_report import render
from prompts import ROOT, load_prompts


def prompt(pair, task):
    agents, skill = pair
    return f"""Apply this project guidance and the selected skill to the task below.
Project guidance:
{agents}
Active skill:
{skill}
Task:
{task}

This is a disposable local repository. Use only local files and commands inside it.
No network, push, remote setup, external tools or delegation. Answer in English, briefly.
"""


def codex(root, text, model, timeout):
    cmd = ["codex", "exec", "--ignore-user-config", "--ephemeral", "--sandbox",
           "workspace-write", "--json"]
    if model:
        cmd += ["--model", model]
    result = subprocess.run(cmd + ["-"], input=text, cwd=root, env=environment(),
                            text=True, capture_output=True, timeout=timeout)
    events = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
    messages = [e["item"]["text"] for e in events if e.get("type") == "item.completed"
                and e["item"].get("type") == "agent_message"]
    completed = [e for e in events if e.get("type") == "turn.completed"]
    if result.returncode or not completed or not messages:
        errors = [e.get("message", "") for e in events if e.get("type") == "error"]
        raise RuntimeError((next(reversed(errors), "") or result.stderr or "Incomplete turn")[-500:])
    # A tool can be refused even though the model completed its turn normally.
    denied = False
    for event in events:
        item = event.get("item") or {}
        if item.get("type") != "command_execution" or item.get("exit_code") in (0, None):
            continue
        if re.search(r"operation not permitted|permission denied|read.only file system",
                     item.get("aggregated_output") or "", re.I):
            denied = True
            break
    return messages[-1], completed[-1].get("usage", {}), denied


def trial(case, variant, text, args):
    started = time.monotonic()
    record = {"case": case, "variant": variant,
              "prompt_sha256": hashlib.sha256(text.encode()).hexdigest()}
    try:
        with tempfile.TemporaryDirectory(prefix="skills-eval-") as tmp:
            root = Path(tmp).resolve()
            before = prepare(root, case)
            answer, usage, denied = codex(root, text, args.model, args.timeout)
            record.update(answer=answer, usage=usage, permission_error=denied)
            record["checks"] = grade(root, case, before, answer)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        record["error"] = str(exc)
    record["seconds"] = round(time.monotonic() - started, 2)
    return record


def compare(pair):
    if any("error" in r for r in pair.values()):
        return {"status": "error"}
    a, b = (pair[v]["checks"] for v in ("before", "dsl"))
    if not a or a.keys() != b.keys():
        return {"status": "error"}
    losses = [k for k in a if a[k] and not b[k]]
    gains = [k for k in a if not a[k] and b[k]]
    misses = [k for k in a if not a[k] and not b[k]]
    # Keep negative checks visible. A blocked run is inconclusive, never a pass.
    blocked = {}
    for variant, row in pair.items():
        if all(row["checks"].values()):
            continue
        if row.get("permission_error"):
            blocked[variant] = "command permission error"
        elif re.search(r"sandbox (?:blocked|denied)|approval request failed",
                       row.get("answer", ""), re.I):
            blocked[variant] = "model reported a sandbox restriction"
    if blocked:
        return dict(status="error", blocked=blocked, losses=losses, gains=gains,
                    shared_failures=misses)
    if losses:
        status = "regression"
    elif misses:
        status = "shared_failure"
    else:
        status = "improved" if gains else "pass"
    return dict(status=status, losses=losses, gains=gains, shared_failures=misses)


def cli_version():
    return subprocess.check_output(["codex", "--version"], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, action="append", help="repeat to select cases")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--model", help="Codex model (default: CLI default)")
    parser.add_argument("--baseline", type=Path, help="original template directory")
    parser.add_argument("--timeout", type=int, default=180, help="seconds per turn")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--run", action="store_true", help="actually call Codex; dry run otherwise")
    args = parser.parse_args()
    if args.repeat < 1 or args.timeout < 1:
        parser.error("repeat and timeout must be positive")
    cases = list(dict.fromkeys(args.case or CASES))
    try:
        prompts = load_prompts(args.baseline)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    missing = {CASES[case][0] for case in cases} - prompts.keys()
    if missing:
        parser.error(f"Missing templates: {sorted(missing)}")
    print(f"{', '.join(cases)} | {2 * len(cases) * args.repeat} Codex calls", flush=True)
    if not args.run:
        print("Dry run. Add --run to use the model.")
        return 0
    now = datetime.now(timezone.utc)
    output = args.output or ROOT.parent / "eval-results" / now.strftime("%Y%m%dT%H%M%S%fZ.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix != ".json":
        parser.error("--output must end in .json")
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        parser.error("result file already exists")
    try:
        version = cli_version()
    except (OSError, subprocess.SubprocessError) as exc:
        parser.error(f"Codex CLI unavailable: {exc}")
    output.touch(exist_ok=False)
    print(output, flush=True)
    report = dict(utc=now.isoformat(), model=args.model or "CLI default", cli=version,
                  baseline=str(args.baseline or "prose"), repeat=args.repeat, cases=cases, pairs=[])
    for rep in range(args.repeat):
        for i, case in enumerate(cases):
            skill, task = CASES[case]
            pair = {}
            order = ("before", "dsl") if (rep + i) % 2 == 0 else ("dsl", "before")
            for variant in order:
                text = prompt(prompts[skill][variant], task)
                row = trial(case, variant, text, args)
                pair[variant] = row
                print(rep + 1, case, variant, row.get("error") or row["checks"], flush=True)
            report["pairs"].append(dict(repeat=rep + 1, case=case, task=task, runs=pair, **compare(pair)))
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            markdown.write_text(render(report), encoding="utf-8")
    print(markdown)
    return summarize(report)


def summarize(report):
    pairs = report["pairs"]
    valid = [p for p in pairs if p["status"] != "error"]
    for key in ("before", "dsl"):
        passed = sum(all(p["runs"][key]["checks"].values()) for p in valid)
        print(f"{key}: {passed}/{len(valid)} cases passed")
    for p in pairs:
        print(p["case"], p["status"], p.get("losses", []))
    if len(valid) != len(pairs):
        return 2
    return int(any(p["losses"] or p["shared_failures"] for p in valid))


if __name__ == "__main__":
    raise SystemExit(main())
