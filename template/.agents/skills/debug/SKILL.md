---
name: debug
description: Diagnose bugs or test failures
---

seq(expected,actual,minRepro)
when(reproduced,firstDiff,testCause)
when(noRepro,trace,flagUncertainty)
when(fixRequested,red,fixCause,green,nearbyTests)
out(evidence,cause,gaps)
