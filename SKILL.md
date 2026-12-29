---
name: stata-cli
description: >-
  Use stata-cli for Stata .do files, .dta analysis, regressions, DiD, panel data,
  power calculations and replication checks. Run local Stata commands through
  PyStata and inspect estimates, samples, tables and graphs. Also use for
  Stata 实证分析、双重差分、稳健性检验和论文复现.
---

# stata-cli

Use `stata-cli detect` to locate a licensed Stata 17+ installation. Reference
lookups work without Stata. If the CLI is unavailable, check the project's
Python environment and PATH before suggesting a new installation.

## Choose a reference

Run `stata-cli skill --list` for the catalog. Retrieve just the relevant
topics with `stata-cli skill <topic>` before writing unfamiliar syntax.

| Task | Topic |
| --- | --- |
| Audit keys, merges, missing values and e(sample) | `sample-audit` |
| Plan sample size, power or minimum detectable effect | `power` |
| Distinguish changing controls from changing samples | `robustness` |
| Verify a paper's N, coefficients and standard errors | `replication` |
| Select a DiD design, estimator or event window | `diff-in-diff`, `did`, `event-study` |
| Fit a panel, high-dimensional FE, IV or RD model | `panel`, `reghdfe`, `iv`, `rdrobust` |
| Export estimates or graph coefficients | `estout`, `tables`, `coefplot` |

Check community commands with `which` in Stata. Record required versions
for replication. Avoid changing a project's ado environment without approval.

## Execute and inspect results

Use `stata-cli --json do analysis.do` to run an existing do-file. Review
paths and commands that replace files first. Put global options before
the command. Pass multiline inline code via a quoted heredoc to
`stata-cli run -` so the shell leaves Stata macros intact.

Use a single stream for dependent commands. This example runs in a fresh
session, leaving a running daemon's data untouched.

```bash
stata-cli --no-daemon stream <<'JSONL'
{"id":1,"cmd":"run","code":"sysuse auto, clear\nregress price mpg weight"}
{"id":2,"cmd":"return","type":"e"}
{"id":3,"cmd":"matrix","name":"e(b)"}
{"id":4,"cmd":"matrix","name":"e(V)"}
JSONL
```

Check `success` and match replies by `id`. Confirm the sample size and
coefficient names before reporting estimates. If a connection breaks,
inspect outputs before deciding whether a command can safely be repeated.

For separate commands that need shared state, start a named daemon and
pass the same `--session NAME` to every call. Use a fresh name for each
analysis. Stop only the daemon you started.

```bash
stata-cli --session demo daemon start
stata-cli --session demo run "sysuse auto, clear"
stata-cli --session demo vars price mpg
stata-cli --session demo data --if "price>5000" --rows 5
stata-cli --session demo run "regress price mpg weight"
stata-cli --session demo return e
stata-cli --session demo matrix 'e(b)'
stata-cli --session demo daemon stop
```

For options, timeouts, logs, graphs, labels, macros and frames, use
`stata-cli --help` or `stata-cli <command> --help`. Exit codes 1, 2 and
3 indicate a Stata error, a usage error and an initialization failure.

## Avoid silent errors

- Stata missing values sort above finite numbers. Guard comparisons with
  `!missing(x)`, including treatment dates.
- Check key uniqueness before a merge and inspect the match codes before
  dropping unmatched rows. Check `e(sample)` after the actual fit.
- Store estimates before another estimation command overwrites `e()`.
  Inspect `r()` immediately after the command that produced it.
- For staggered treatment, check timing, controls, event-time support
  and the level of assignment before interpreting a coefficient.
  Report failed checks and distinguish associations from causal estimates.
