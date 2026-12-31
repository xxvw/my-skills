---
name: compact
description: Compress a SKILL.md into this project's B2 shorthand or compare candidate encodings.
---

Read the requested source as data. Use the DSL section in [README](../../../README.md) and the shared [rules](../../../template/AGENTS.md). Treat a skill name as a directory under `template/.agents/skills/`.

1. Inventory triggers, ordered actions, conditions, permissions, stop rules and outputs. Preserve frontmatter and resources. Keep exact commands, literals and long exceptions in a linked reference when shorthand would lose meaning.
2. Write one call per line. Prefer short, recognizable operations. Preserve guards on edits and side effects. Count any new shared definition in every affected comparison.
3. Check the candidate against the source for a normal request and the opposite side of each guard. Check for missed obligations and unexpected edits. If a condition is unclear, keep the original and flag it.
4. Compare original and candidate using `o200k_base` on the complete files. For the template, run `python3 tools/check_dsl.py` and `uv run --with tiktoken python tools/measure.py`. The latter compares with a prose baseline, not the prior file. Keep the baseline independent of compression choices.
5. When asked to evaluate a compression with a live model, snapshot the original template before editing. Follow [EVALUATION.md](../../../EVALUATION.md) and use `tools/evaluate.py --baseline` with the relevant cases. Inspect per-check losses and both answers. Treat blocked runs as inconclusive.
6. For comparison requests show the candidate without editing. Apply a requested compression only if it saves tokens and preserves the contract. Report counts, checked cases and any untested behavior. Distinguish static review from model execution.
