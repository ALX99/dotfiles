---
name: end-state-refactor
description: Simplify a function, change, or subsystem while preserving intended behavior. Use for everyday cleanup or deeper refactoring; no API change is required.
disable-model-invocation: true
---

# End-State Refactor

Preserve intended behavior, not the current implementation. Write the direct version an experienced maintainer of the project's language and framework would choose. A reader should be able to follow the common path, see where failures go, and find the one place to change a rule. Use the stack's built-in behavior instead of recreating it. Keep an abstraction when it simplifies callers or keeps a design decision in one place; otherwise prefer plain code.

1. **Understand the work.** Read the target and its callers. Identify what must stay true. Trace state, effects, and failures only far enough to distinguish required behavior from accidental machinery.
2. **Find the direct version.** How would you write this on the supported stack if the current helpers didn't exist? Before extracting a helper, ask whether the operation can disappear. Derive values from their owner instead of keeping copies in sync.
3. **Make the smallest coherent change.** If a local edit solves the problem, stop there. If the complexity comes from a bad boundary, fix it and its affected callers within scope; don't polish the workaround. Remove superseded paths. Ask before breaking an external contract.
4. **Verify the result.** Exercise the behavior at risk, run relevant checks, and reread the diff. What does the next maintainer no longer have to understand or keep in sync? Favor fewer lines when equally clear; don't compress readable code or rewrite what's already simple.
