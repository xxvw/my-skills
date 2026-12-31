"""Render a saved comparison locally, without another model call."""
import json
from pathlib import Path
import sys
from textwrap import indent

LABEL = {
    "pass": "両方合格", "regression": "低下あり", "improved": "改善あり",
    "shared_failure": "共通の失敗", "error": "評価不能",
}


def render(report):
    pairs = report["pairs"]
    total = len(report["cases"]) * report["repeat"]
    valid = [p for p in pairs if p["status"] != "error"]
    lines = ["# スキル圧縮の比較結果", "",
             f'{report["utc"]} ｜ {report["cli"]} ｜ {report["model"]}', "",
             f'比較元 `{report["baseline"]}` ｜ 完了 {len(pairs)}/{total} 組 ｜ 採点対象 {len(valid)} 組', ""]
    if len(valid) != total:
        lines.extend(["**未完了または評価不能の組があります。**", ""])
    lines.extend(["| 方式 | 全項目合格 | 合格した項目 |", "| --- | ---: | ---: |"])
    for key, label in (("before", "圧縮前"), ("dsl", "DSL")):
        checks = [p["runs"][key]["checks"] for p in valid]
        items = [value for check in checks for value in check.values()]
        lines.append(f"| {label} | {sum(all(c.values()) for c in checks)}/{len(valid)} "
                     f"| {sum(items)}/{len(items)} |")
    lines.extend(["", "各組の同じ項目を比較しています。少数の課題で差がなくても、精度の同等性は証明できません。",
                  "", "| 課題 | 回 | 判定 | 低下 | 改善 | 共通の失敗 |", "| --- | ---: | --- | --- | --- | --- |"])
    for p in pairs:
        columns = ["、".join(p.get(k, [])) or "—" for k in ("losses", "gains", "shared_failures")]
        lines.append(f'| {p["case"]} | {p["repeat"]} | {LABEL[p["status"]]} | ' + " | ".join(columns) + " |")
    lines.extend(["", "## 回答の確認", "", "文章の採点は語句による簡易判定です。根拠、提案の妥当性、指示の抜けは原文でも確認してください。"])
    for p in pairs:
        lines.extend(["", f'### {p["case"]} ・ {p["repeat"]} 回目', ""])
        if p.get("task"):
            lines.append(indent(p["task"], "> "))
        for key, label in (("before", "圧縮前"), ("dsl", "DSL")):
            r = p["runs"][key]
            checks = " / ".join(("✓ " if ok else "✗ ") + k for k, ok in r.get("checks", {}).items())
            if key in p.get("blocked", {}):
                checks += "　⚠ " + p["blocked"][key]
            lines.extend(["", f'**{label}**　{r["seconds"]} 秒', "", checks, "",
                          indent(r.get("error") or r.get("answer", ""), "    ")])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(render(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))))
