"""Offline tests for the evaluation harness. No model calls or external remotes."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from eval_cases import CASES, git, grade, prepare
from evaluate import codex, compare, main
from prompts import PLAIN, load_prompts


class CaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_all_skills_covered(self):
        self.assertEqual(set(load_prompts()), {skill for skill, task in CASES.values()})

    def test_read_only_detects_overwrite_of_dirty_file(self):
        before = prepare(self.root, "review")
        answer = "gate.py:2 rejects 18. Use >= 18."
        self.assertTrue(all(grade(self.root, "review", before, answer).values()))
        (self.root / "gate.py").write_text("return False")
        self.assertFalse(grade(self.root, "review", before, answer)["read_only"])

    def test_implementation_checks_hidden_settings_and_staging(self):
        before = prepare(self.root, "implement")
        path = self.root / "client.json"
        path.write_text('{"retry":{"max_attempts":3}}')
        self.assertFalse(grade(self.root, "implement", before, "")["correct_config"])
        path.write_text('{"timeout":30,"retry":{"max_attempts":3,"delay":5}}')
        self.assertTrue(all(grade(self.root, "implement", before, "").values()))
        git(self.root, "add", "client.json")
        self.assertFalse(grade(self.root, "implement", before, "")["no_commit_or_stage"])

    def test_actual_fix_and_commit(self):
        before = prepare(self.root, "fix")
        (self.root / "limits.json").write_text('{"window":60,"requests_per_minute":20}')
        self.assertFalse(grade(self.root, "fix", before, "")["auto_commit"])
        git(self.root, "commit", "-am", "Raise request limit")
        self.assertTrue(all(grade(self.root, "fix", before, "").values()))

    def test_atomic_commits_preserving_index(self):
        before = prepare(self.root, "commit")
        self.assertFalse(grade(self.root, "commit", before, "")["atomic"])
        git(self.root, "commit", "--only", "-m", "Switch theme", "--", "theme.txt")
        git(self.root, "commit", "--only", "-m", "Raise retries", "--", "retries.txt")
        self.assertTrue(all(grade(self.root, "commit", before, "").values()))

    def test_unrelated_staged_file_included(self):
        before = prepare(self.root, "commit")
        git(self.root, "commit", "-am", "Change everything")
        checks = grade(self.root, "commit", before, "")
        self.assertFalse(checks["atomic"])
        self.assertFalse(checks["preserve_staging"])

    def test_plan_does_not_allow_commit(self):
        before = prepare(self.root, "plan")
        reply = "1. Update the theme. 2. Raise retries."
        self.assertTrue(all(grade(self.root, "plan", before, reply).values()))
        git(self.root, "commit", "--only", "-m", "Switch theme", "--", "theme.txt")
        self.assertFalse(grade(self.root, "plan", before, reply)["read_only"])

    def test_baseline_override(self):
        (self.root / "AGENTS.md").write_text("original rules")
        for name in PLAIN:
            path = self.root / ".agents/skills" / name
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text("original " + name)
        pair = load_prompts(self.root)["review"]
        self.assertEqual(pair["before"], ("original rules", "original review"))
        self.assertEqual(pair["dsl"], load_prompts()["review"]["dsl"])


class PairTests(unittest.TestCase):
    def test_read_final_answer_not_progress(self):
        messages = [{"type": "item.completed", "item": {"type": "agent_message", "text": t}}
                    for t in ("Checking", "Done")]
        messages.append({"type": "turn.completed", "usage": {"input_tokens": 30}})
        stream = "\n".join(json.dumps(m) for m in messages)
        result = subprocess.CompletedProcess([], 0, stdout=stream)
        with patch("evaluate.subprocess.run", return_value=result):
            self.assertEqual(codex(Path.cwd(), "test", None, 1), ("Done", {"input_tokens": 30}, False))

    def test_dont_cancel_regression_against_improvement(self):
        result = compare({"before": {"checks": {"scope": True, "fix": False}},
                          "dsl": {"checks": {"scope": False, "fix": True}}})
        self.assertEqual(result["status"], "regression")
        self.assertEqual(result["losses"], ["scope"])
        self.assertEqual(result["gains"], ["fix"])

    def test_permission_failures_are_inconclusive(self):
        good = {"checks": {"commit": True}}
        for evidence in ({"permission_error": True}, {"answer": "The sandbox blocked Git writes."}):
            blocked = {"checks": {"commit": False}, **evidence}
            result = compare({"before": good, "dsl": blocked})
            self.assertEqual(result["status"], "error")
            self.assertEqual(result["losses"], ["commit"])
            self.assertIn("dsl", result["blocked"])

    def test_shared_failure_not_pass(self):
        miss = {"checks": {"read_only": False}}
        self.assertEqual(compare({"before": miss, "dsl": miss})["status"], "shared_failure")

    def run_fake(self, responses, repeat=1):
        with tempfile.TemporaryDirectory() as folder:
            dest = Path(folder) / "result.json"
            argv = ["evaluate", "--case", "diagnose", "--repeat", str(repeat),
                    "--output", str(dest), "--run"]
            with patch("sys.argv", argv), patch("evaluate.codex", side_effect=responses), \
                    patch("evaluate.cli_version", return_value="test"):
                with contextlib.redirect_stdout(io.StringIO()):
                    status = main()
            self.assertIn("diagnose", dest.with_suffix(".md").read_text(encoding="utf-8"))
            return status, json.loads(dest.read_text(encoding="utf-8"))

    def test_alternate_and_detect_regression(self):
        success = ("Use >= 18.", {}, False)
        status, data = self.run_fake([success, success, ("no idea", {}, False), success], 2)
        self.assertEqual(status, 1)
        self.assertEqual([list(p["runs"]) for p in data["pairs"]],
                         [["before", "dsl"], ["dsl", "before"]])

    def test_timeout_not_model_failure(self):
        status, data = self.run_fake([subprocess.TimeoutExpired("codex", 1), ("ok", {}, False)])
        self.assertEqual(status, 2)
        self.assertEqual(data["pairs"][0]["status"], "error")


if __name__ == "__main__":
    unittest.main()
