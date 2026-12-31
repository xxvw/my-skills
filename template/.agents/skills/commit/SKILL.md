---
name: commit
description: Plan or create atomic Git commits in English
---

inspect(status,staged,unstaged,untracked)
split(scope,smallestAtomic,oneIntent,green,depsFirst)
English(imperativeSubject,optionalBody)
preserve(unrelated(index,worktree))
when(commitRequested,each(unit,stageOnly(unitHunks),verifyStagedDiff,check,commit,pushPerAGENTS))
out(subjects,hashes,remaining)
