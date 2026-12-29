# Reproduce a reported result

Choose a target before rerunning the analysis. Record the paper version,
table and column, outcome, regressor, expected N, coefficient, standard
error, displayed precision and variance estimator. Keep the reference
values independent of the verification run.

## Check a known result

This fixture checks a two-sided OLS table entry for the price coefficient
on mpg in Stata's auto dataset. The reported coefficient is −238.89
with conventional standard error 53.08. Run in a fresh Stata session.

```stata
sysuse auto, clear
isid make
regress price mpg
assert e(N) == 74
assert abs(_b[mpg] - (-238.89)) < .005
assert abs(_se[mpg] - 53.08) < .005
display "Verified N, b and SE for mpg"
```

The tolerance is half a unit of the last displayed decimal. Inspect
exact halfway cases under the publication's rounding rule. Compare
unrounded machine outputs at a separately justified tolerance.

## Verify an analysis with stata-cli

Review the do-file, working directory, data paths, dependencies and
output paths first. Use a clean copy of the project. Record Stata version,
ado versions, inputs, random seed and any files unavailable to you.
Preserve the original outputs for comparison.

```bash
stata-cli --no-daemon --json do verify.do
```

For a machine-readable audit, keep the fit and lookups in one session.

```bash
stata-cli --no-daemon stream <<'JSONL'
{"id":1,"cmd":"run","code":"sysuse auto, clear\nregress price mpg"}
{"id":2,"cmd":"return","type":"e"}
{"id":3,"cmd":"matrix","name":"e(b)"}
{"id":4,"cmd":"matrix","name":"e(V)"}
JSONL
```

Check every reply's success flag. Match coefficients by name and use
the square root of the corresponding variance diagonal for the SE.
If N differs, run `stata-cli skill sample-audit`. If N agrees but b differs,
compare row identifiers, weights, transformations and omitted categories.
If only the SE differs, check clustering and finite-sample adjustments.
For each target report expected, observed, difference and verdict.
Mark missing inputs as blocked and keep discrepancies in the report.
