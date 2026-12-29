# Audit the estimation sample

Build a sample ledger with columns for step, observations, unique units,
excluded observations, and reason. Start at the raw population and finish
with the rows actually used by the estimator. For panel data count units
and periods separately. A stable row count can hide a changed population.

## Check the unit of observation

Run the example in a fresh session. It uses Stata's bundled auto data.
The car model identifies a row here. For a panel, check the full key with
`isid firm_id year` and inspect failures with `duplicates report firm_id year`.
Investigate duplicate keys before choosing an aggregation rule.

```stata
sysuse auto, clear
isid make
count
assert r(N) == 74
misstable summarize price mpg weight rep78
generate byte eligible = !missing(price, mpg, weight, rep78)
tabulate foreign eligible, row
quietly regress price mpg weight i.rep78
generate byte used = e(sample)
tabulate eligible used, missing
assert used == eligible
count if !used
assert r(N) == 5
```

The example loses five cars to missing repair ratings. A mismatch between
eligibility and `e(sample)` in a real model calls for checking weights,
singletons, lags, restrictions and missing fixed effects. Save the flag
before the next estimation replaces it.

## Check a merge before restricting the sample

For a firm-year panel joined to a firm lookup, verify `isid firm_id` in
the lookup first. In the panel, record the row count, run
`merge m:1 firm_id using "lookup.dta", generate(join_flag)` and tabulate
`join_flag`. Count master-only and using-only records separately. Check
that the matched plus master-only count equals the original panel count.
Retain the join flag until you can explain losses by period and treatment
group. If either side has missing keys, resolve them before joining.

Report where losses concentrate. A sample restriction correlated with
treatment may change the target population even if only a few rows vanish.
Continue with `stata-cli skill robustness` to isolate sample effects.
