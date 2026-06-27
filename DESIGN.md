# refactor-gate — design

**One-liner:** A manual diagnostic that judges whether a project has crossed the
complexity threshold where a decoupling refactor pays off — and, just as
importantly, when it has *not*. Emits a scored 3-state verdict and stops. It
maintains no document and performs no refactor.

## Why this exists

Software gets complex gradually as requirements accrete. `code-carefully` keeps
individual edits surgical, but it never tells you *when the structure itself*
has become the problem. This skill is the explicit, opt-in gate for that
decision — run it occasionally, get a grounded GO/NO-GO, decide for yourself.

It is deliberately NOT an always-on architecture-doc maintainer. Most projects
in this workspace are single-file scripts / HTML; forcing module docs on them
would be exactly the over-design this skill exists to detect.

## Core model: complexity × leverage

A refactor is worth it only when the code is *both* tangled enough AND still
earning continued investment. Two clusters, each scored, combined with a hard
AND-gate — both must be high:

|                     | low leverage                                            | high leverage          |
|---------------------|--------------------------------------------------------|------------------------|
| **low complexity**  | NOT-YET (too small; `code-carefully` is enough)        | NOT-YET (too small)    |
| **high complexity** | NOT-YET (**complex but done & stable — don't gold-plate**) | **REFACTOR-NOW**   |

The bottom-left cell is the anti-over-design guard: high complexity *alone*
never justifies a refactor; the code must still be actively edited and actively
costing you.

## Scorecard (5 axes, 0–2 each)

**Complexity cluster**
- **Size (context-fit)** — static: `git ls-files` + `wc -l` (total LOC, file
  count, longest file); no external counter needed. 2 = whole thing won't fit
  one working context / longest file ≳ 600 lines.
- **Tangle** — LLM read (dir structure as hint). Measures how much distinct
  responsibilities are *mashed together within a unit*, not how many there are.
  0 = cleanly separated (a tidy collection of small parts scores 0 here). 2 = ≥ 3
  responsibilities knotted together with no clean seam.
- **Coupling** — python: a stdlib `ast` import-edge walk with a hand-rolled
  fan-out + cycle check (no `grimp` / `networkx` dependency); polyglot / HTML /
  shell: grep imports + LLM read. 2 = a local change triggers non-local breakage
  (high fan-out / cycles / shared mutable state).

**Leverage cluster**
- **Churn** — static: `git log --name-only` over the churn window (default 90d).
  2 = edited repeatedly (refactor amortizes). Non-git repo → N/A → treated as low.
- **Friction** *(optional, user-reported only)* — not measured automatically;
  you volunteer a 0/1/2 when a codebase has been actively painful to work in.
  Omitted by default. The git-grep proxy (noisy) and the LLM-structural read (it
  just re-scores the tangle the complexity axes already cover) are both dropped.
  2 = it bites you every single time you touch it.

Combine within each cluster into a cluster score, then apply a rule. The
**verdict is a deterministic rule over the two cluster scores — the LLM does not
re-judge it holistically**; LLM judgment enters only at axis scoring (the
scorecard above). This keeps the verdict auditable and low-variance across runs.
Cluster scores: `C = mean(Size, Tangle, Coupling)`. Leverage is `L = Churn`
by default; when you supply Friction, `L = mean(Churn, Friction)` — so a low
Friction can veto a churn-driven GO. Cross-cluster combination is a **hard
AND-gate** — a weighted blend would let high complexity alone trigger a
refactor, defeating the over-design guard. (Constants `θ_high`, `θ_low` are set
under Cutoffs below; all v0.)
- **REFACTOR-NOW** — `C ≥ θ_high` AND `L ≥ θ_high`.
- **NOT-YET** — `C < θ_low` OR `L < θ_low` (too simple, or complex-but-done).
- **WATCH** — in between; name the signal to watch for.

### Cutoffs (v0 — expect multiple tuning rounds)

No constant here is "right" yet — all are starting anchors, re-tuned after real
runs. In SKILL.md they live in **one labelled config block** so each tuning
round is a single-place edit.

Cutoff style is **per-axis**, matched to the axis's nature:
- **Churn** — mechanical (commit frequency is language-agnostic).
- **Size** — anchored band: tools give raw numbers, the LLM assigns the band
  against the anchors and may deviate with a one-line reason (600 lines of HTML
  ≠ 600 lines of Python).
- **Tangle / Coupling** — LLM against the rubric (semantic).
- **Friction** — user-reported only; optional, omitted by default.

| axis | 0 | 1 | 2 |
|------|---|---|---|
| **Size** (total LOC / longest file) | ≲ 300 / one glance | 300–1500 / longest 300–600 | ≳ 1500 / longest ≳ 600 / won't fit one working context |
| **Churn** (git, last 90 days) | ~dormant, a few commits | steady trickle | frequent (≳ 1 commit/wk sustained, or several files repeatedly churned) |

Cluster thresholds (0–2 mean scale): **`θ_high = 1.3`**, **`θ_low = 1.0`**.
Churn window default: **90 days** (configurable).

## Flow

1. **Static triage** (seconds): `git ls-files` + `wc` for Size, `git log` for
   Churn, a stdlib `ast` walk for the Coupling graph.
2. **LLM read**: score Tangle, calibrate Coupling semantically, fold in
   user-supplied Friction if provided.
3. **Emit**: print scorecard + verdict + one-line rationale. Stop.

Dependency-free — git + grep + stdlib python (interp pinned to
`python3`); no `tokei` / `grimp` / etc.

## Scope / invocation / output

- `/refactor-gate [path]` — path defaults to cwd; treated as one project
  (ideally a git repo, for the churn axis).
- **One unit, no auto-decompose.** A tidy collection of independent subdirs
  scores low Tangle + low Coupling → NOT-YET, so pointing it at a monorepo root
  is safe. When Size is high but Coupling ≈ 0 across many independent subdirs, it
  adds a one-line note suggesting you re-point at a specific subdir.
- Manual-only. Prints to terminal. Writes no file.

## Non-goals (YAGNI)

- Does not maintain `ARCHITECTURE.md` / `CONTEXT.md` or any standing doc.
- Does not perform or plan the refactor. On REFACTOR-NOW it just says so; the
  user opens brainstorming / the refactor themselves.
- Not auto-triggered; no periodic nudge.

## Soft spots (revisit after first real run)

- **All cutoff constants** (`θ_high`, `θ_low`, Size/Churn bands, churn window)
  are v0 — expect several tuning rounds against real runs.
- **Friction** is the sole pain signal but is optional and user-reported, so a
  run with no Friction input leans entirely on Churn for leverage.
- **Coupling** degrades to grep + LLM on polyglot / HTML / shell projects with
  no clean import graph.
- Name `refactor-gate` is provisional (alternatives: `assess-refactor`,
  `decouple-check`).
