---
name: end-state-refactor
description: Simplify existing code while preserving intended behavior. Use for everyday cleanup, removing unnecessary machinery, or reworking a prototype into maintainable code.
disable-model-invocation: true
---

# End-State Refactor

Preserve the behavior people rely on, not the design you found. Aim for code where a maintainer can follow the common path, see how failures are handled, and find one place to change a rule.

1. **Trace the requirement.** Follow the affected behavior through its callers and tests. Trace state, effects, and failures only until you can distinguish what must happen from how it happens today.
2. **Design from the behavior.** If this code didn't exist, how would you implement it with the project's supported language and framework? Before extracting a helper, ask whether the operation can disappear. For queues, caches, or synchronized copies, identify what the direct version would get wrong or make too slow. Measure a representative workload only when the result would change the choice.
3. **Remove the cause.** If the direct version meets the need, use it and delete the superseded path. Fix affected callers within scope rather than wrapping a workaround. Keep an abstraction when it simplifies callers or gives a rule one owner. Ask before breaking an external contract.
4. **Check the result.** Exercise the behavior most likely to regress and run the required checks. Judge the diff by what a maintainer no longer has to track, not just by lines removed. If the existing code is already the clearest correct version, leave it alone.
