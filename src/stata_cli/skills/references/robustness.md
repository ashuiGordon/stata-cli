# Separate sample changes from model changes

When adding controls changes the estimate, compare three specifications.
Use A for the original sample, B for the original model on the final
sample and C for the expanded model on that same sample. Keep weights,
outcome units and the variance estimator fixed for this comparison.

## A runnable comparison

Use a fresh Stata session. The optional control has five missing values.
The coefficient on mpg is a descriptive association in this example.

```stata
sysuse auto, clear
quietly regress price mpg weight, vce(robust)
estimates store A
scalar b_A = _b[mpg]
quietly regress price mpg weight i.rep78, vce(robust)
generate byte common = e(sample)
estimates store C
scalar b_C = _b[mpg]
quietly regress price mpg weight if common, vce(robust)
assert e(sample) == common
estimates store B
scalar b_B = _b[mpg]
estimates table A B C, keep(mpg) b(%10.3f) se(%10.3f) stats(N)
display "Sample change = " b_B - b_A
display "Model change  = " b_C - b_B
```

A uses 74 cars. Both B and C use the same 69 cars. The two differences
add up to C minus A. This arithmetic depends on the comparison order.
If the sample assertion fails, identify the rows lost by each fit and
re-estimate both on a verified intersection before comparing coefficients.

## Decide which checks answer the research question

- For panel models, document which variation identifies the coefficient
  after each set of fixed effects. Record the clustering unit and number
  of clusters. Changing a variance estimator alone tests inference.
- For staggered treatment, define the comparison group and support at
  each event time. See `stata-cli skill did` and `stata-cli skill event-study`.
- Pick placebo dates or outcomes with a substantive reason to expect
  no effect. State how many tests were run and report failed checks too.

Report estimates, uncertainty intervals and sample counts together.
Explain changes in magnitude relative to a meaningful effect size.
Keep exploratory checks separate from the planned specifications.
