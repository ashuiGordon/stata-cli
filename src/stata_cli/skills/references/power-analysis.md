# Power, Sample Size, and Minimum Detectable Effects in Stata

Suppose a tutoring program must improve test scores by at least 3 points to
justify its cost. Prior cohorts suggest a control mean of 50 and a common
standard deviation of 12. Use a two-sided test at 5% and equal allocation.
These examples use only built-in commands and require no dataset.

## Choose the unknown

```stata
* How many independent students do we need for 80% power?
power twomeans 50 53, sd(12) alpha(.05) power(.80)
display "Total students required = " r(N)

* With 400 students in total, what is the power for a 3-point gain?
power twomeans 50 53, sd(12) alpha(.05) n(400)
display "Power = " r(power)

* With 400 students, what gain would we detect with 80% power?
power twomeans 50, sd(12) alpha(.05) n(400) power(.80)
display "MDE in score points = " r(delta)

* If schools are randomized, how many schools per arm do we need?
power twomeans 50 53, sd(12) m1(20) m2(20) rho(.05) alpha(.05) power(.80)
display "Schools per arm = " r(K1) " and " r(K2)
```

The third command omits the treatment mean so Stata solves for it. Compare
the minimum detectable effect (MDE) with 3 points. If the MDE exceeds 3,
the design falls short of 80% power for the gain that matters.

## Match the design

- Under individual randomization, `n(400)` gives 200 students per arm
  by default. Use `n1()` and `n2()` for unequal group sizes.
- The school design assumes 20 students per school and an intraclass
  correlation of 0.05. Vary `rho()` across plausible values and report
  both school and student counts. For unequal school sizes, check
  `cvcluster()`.
- For staggered adoption or repeated outcomes, simulate the planned
  assignment, estimator, and inference procedure. See
  `stata-cli skill bootstrap-simulation`.

Justify the target effect and variance before examining treatment results.
After estimation, report the estimate and confidence interval. Plugging the
observed estimate back into a power calculation cannot establish that a
nonsignificant result rules out meaningful effects.

See Stata's manuals for [independent groups](https://www.stata.com/manuals/pss-2powertwomeans.pdf)
and [cluster randomization](https://www.stata.com/manuals/pss-2powertwomeanscluster.pdf).
