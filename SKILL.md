---
name: refactor-gate
description: Use when deciding whether a project has grown tangled enough that a decoupling / restructuring refactor is worth it — or is still too small or too "done" to bother. Triggers — "should I refactor this", "is it worth restructuring", "time to split this into modules", complexity creeping up in a codebase you keep editing. Manual-only, invoked as /refactor-gate [path].
---

# Refactor-Gate

## Overview

A diagnostic that answers one question: **is this project worth a decoupling refactor right now?** It scores **complexity × leverage** — a refactor pays off only when the code is *both* tangled enough AND still actively earning edits. High complexity alone never triggers it (don't gold-plate a complex-but-done thing).

Output is a scorecard + a 3-state verdict (**REFACTOR-NOW / WATCH / NOT-YET**) printed to the terminal. It writes no file, plans nothing, stops at the verdict. Re-run anytime; it keeps no state.

## When to use

- Unsure whether a growing codebase has crossed the line into "needs restructuring".
- You want a grounded GO/NO-GO instead of a gut call.

**When NOT to use**

- A single small file / script → just edit it (`code-carefully`); the answer is NOT-YET.
- You've already decided to refactor → skip the gate, go design it.

## Procedure

1. **Static triage** — run the helper (sits next to this SKILL.md), read its JSON:
   ```
   python3 <skill-dir>/metrics.py <path>
   ```
   It reports Size, Churn, and (for python) an import graph. Dependency-free.
2. **Read the code** — open the longest files + entry points named in the JSON. Score the semantic axes (Tangle, and calibrate Coupling).
3. **Score 5 axes 0–2**, compute the cluster means, **apply the verdict rule**. The verdict is the *rule's* output — do NOT re-judge it holistically.
4. **Print** the scorecard + verdict + one-line rationale. Stop.

## Axes & where each score comes from

| axis | cluster | source |
|---|---|---|
| Size | complexity | helper JSON → band mechanically (see config) |
| Tangle | complexity | YOU read the code — how much are distinct responsibilities mashed together *within a unit* (NOT how many there are) |
| Coupling | complexity | helper fan-out / internal-edge magnitude → YOU calibrate (read for real cycles / blast radius); non-python → grep imports + read |
| Churn | leverage | helper JSON → band mechanically |
| Friction | leverage | user-reported only — omit unless the user volunteered a 0–2 |

## Config (the one place to tune — all v0, expect iteration)

```
θ_high = 1.3       # cluster mean to count as "high"
θ_low  = 1.0       # cluster mean below which → NOT-YET
churn_window = 90  # days

Size     0: ≲300 LOC / one glance   1: ~300–1500 or longest 300–600   2: ≳1500 or longest ≳600 / won't fit one context
Churn    0: ~dormant                1: steady trickle                 2: frequent (≳1 commit/wk sustained, or files repeatedly churned)
Tangle   0: cleanly separated       1: some mixing                    2: ≥3 responsibilities knotted with no clean seam
Coupling 0: islands                 1: some shared deps               2: local change → non-local breakage (high fan-out / cycles / shared mutable state)
Friction 0: painless                1: occasional friction            2: bites every time you touch it
```

## Verdict rule

```
C = mean(Size, Tangle, Coupling)
L = Churn                       (default)
L = mean(Churn, Friction)       if the user gave Friction   # a low Friction can veto a churn-driven GO

REFACTOR-NOW : C ≥ θ_high AND L ≥ θ_high
NOT-YET      : C < θ_low  OR  L < θ_low        (too small, or complex-but-done)
WATCH        : otherwise — say which axis must move to reach GO
```

Cross-cluster is a **hard AND-gate**, never a blend — a blend lets high complexity alone trigger a refactor, the exact failure this gate exists to prevent.

## Output format

```
refactor-gate: <path>
  complexity C=_   size _ (_ LOC, longest _)   tangle _ (_)   coupling _ (_)
  leverage   L=_   churn _ (_ commits/90d)     friction _/—
  → VERDICT — <one-line rationale; name the binding axis>
```

## Common mistakes

- **Letting the LLM re-judge the verdict.** The verdict is the rule's output. Judgment belongs in the axis scores only — that keeps it auditable and low-variance.
- **Scoring Tangle as a count of responsibilities.** It's how *mashed together* they are, not how many. A tidy monorepo of 40 independent dirs scores Tangle 0, Coupling 0 → NOT-YET (correct). Don't let high Size on a clean collection fake a GO.
- **Inventing a Friction score.** Omit it unless the user actually reported pain; a guessed Friction just re-counts complexity.
- **Running on a monorepo root expecting per-subproject verdicts.** It assesses the path as one unit. If Size is high but the subdirs are independent, point it at one subdir.
