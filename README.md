# refactor-gate

A manual diagnostic for one question: **is this project worth a decoupling refactor right now?**

It scores **complexity × leverage** — a refactor pays off only when the code is *both* tangled enough AND still actively earning edits. High complexity alone never triggers it (don't gold-plate a complex-but-done thing); neither does mere activity on something small.

Output is a scorecard + a 3-state verdict — **REFACTOR-NOW / WATCH / NOT-YET** — and nothing else. It writes no file, plans nothing, keeps no state. Re-run anytime.

## How the verdict works

Five axes, each scored 0–2, in two clusters:

- **complexity** = mean(Size, Tangle, Coupling)
- **leverage** = Churn (+ optional, user-supplied Friction)

The verdict is a **deterministic AND-gate** over the two cluster means (`θ_high = 1.3`, `θ_low = 1.0`) — not an LLM gestalt. An LLM's judgment enters only when scoring the semantic axes (Tangle, Coupling); the final call is a transparent rule you can re-derive by hand. See [`SKILL.md`](SKILL.md) for the rubric and [`DESIGN.md`](DESIGN.md) for the full rationale.

The guard that matters: **high complexity alone never fires.** A big but finished, no-longer-edited codebase scores low leverage → NOT-YET. A tidy collection of many small independent units scores low Tangle/Coupling → NOT-YET.

## Use

Built as a [Claude Code](https://claude.com/claude-code) skill. Drop this directory into `~/.claude/skills/refactor-gate/` (or symlink it) and invoke:

```
/refactor-gate [path]
```

The static-triage helper is plain Python (stdlib + `git` only — no dependencies) and runs standalone too:

```
python3 metrics.py <path>      # → JSON: Size, Churn, python import-graph evidence
```

`metrics.py` gathers the mechanical signals; the skill reads the code to score the semantic axes, then applies the rule.

## Status

The cutoff constants (`θ_high`, `θ_low`, the Size/Churn bands, the 90-day churn window) are **v0** — starting anchors meant to be tuned against real runs. They live in one config block in `SKILL.md`, so retuning is a single-place edit.

## License

MIT — see [LICENSE](LICENSE).
