---
name: review
description: Review diffs for defects
---

seq(diff,acceptanceCriteria,callers,failurePaths)
out(newBugs(bySeverity,file,line,trigger,impact,fix))
when(none,out(none,testGaps))
