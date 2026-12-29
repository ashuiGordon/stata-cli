# Modern Difference-in-Differences Packages in Stata

## Introduction

Traditional two-way fixed effects (TWFE) regression can produce biased estimates under staggered treatment adoption with heterogeneous effects. TWFE can compare newly treated units with already-treated units. Some group-time effects may receive negative implicit weights.

**Modern packages solve this by:**
- Using only valid comparisons (never-treated or not-yet-treated as controls)
- Explicitly modeling treatment effect heterogeneity
- Providing transparent aggregation schemes

**Packages covered:**
- **csdid**: Callaway-Sant'Anna group-time ATTs with flexible aggregation
- **did_multiplegt**: de Chaisemartin-D'Haultfoeuille with built-in placebos and dynamics
- **did_imputation**: Borusyak-Jaravel-Spiess imputation-based estimator
- **hdidregress / xthdidregress**: Stata 18+ heterogeneous DiD (AIPW, IPW, RA, TWFE)
- **eventstudyinteract**: Sun-Abraham interaction-weighted estimator
- **Stacked event study**: Manual construction of cohort-specific panels

### Installation

```stata
* Core packages
ssc install csdid
ssc install drdid
ssc install did_multiplegt
ssc install did_imputation
ssc install eventstudyinteract
ssc install bacondecomp

* Supporting packages
ssc install reghdfe
ssc install ftools
ssc install avar
ssc install boottest
ssc install coefplot
ssc install event_plot
```

## Diagnosing the Problem: Goodman-Bacon Decomposition

```stata
ssc install bacondecomp

* Balanced panel with an absorbing binary exposure (0 before adoption, 1 after)
xtset unit_id year
bacondecomp outcome treated, ddetail
```

Inspect comparisons involving already-treated controls. The weights on the 2x2 comparisons differ from the implicit weights on individual group-time treatment effects. A disagreement between estimators alone cannot diagnose bias.

## Data Structure Requirements

For staggered, absorbing treatment in annual panel data, distinguish the first treatment year from current exposure. Verify never-treated status against the data source before coding it. Unknown adoption dates require separate investigation.

```stata
* treatment_year is constant within unit, with 0 for verified never-treated units
isid unit_id year
assert !missing(treatment_year) & treatment_year >= 0
bysort unit_id (year): assert treatment_year == treatment_year[1]
generate byte treated = treatment_year > 0 & year >= treatment_year

* did_imputation and eventstudyinteract require missing dates for never-treated units
generate first_treatment = treatment_year if treatment_year > 0
```

---

## csdid: Callaway and Sant'Anna (2021)

Estimates group-time ATTs (ATT(g,t)) and aggregates them flexibly. These examples use the [SSC csdid syntax](https://github.com/friosavila/stpackages/blob/main/csdid/csdid.sthlp). Check `which csdid` and `help csdid` for the installed version.

### Syntax

```stata
csdid outcome [covariates], ///
    ivar(unit_id) time(time_var) gvar(first_treat_var) ///
    [method(dripw|reg|ipw)] [notyet] [long2]
```

**Key options:**
- `gvar()` holds the first treatment period, coded **0** for never-treated controls. Check for observations before adoption in each cohort.
- `method(dripw)` uses doubly robust estimation. Check overlap and whether the covariates precede treatment.
- `method(reg)` uses outcome regression.
- `method(ipw)` uses inverse probability weighting.
- The default control group consists of never-treated units where available. `notyet` includes units still awaiting treatment as well. Without never-treated units, the command falls back to not-yet-treated comparisons. Check support at each date.
- `long2` changes the pre-treatment contrasts to use a common base immediately before adoption. It does not select controls.
- `wboot(reps(999)) rseed(12345)` sets wild bootstrap repetitions and seed.

### Basic Usage

```stata
csdid wage_outcome age grade, ///
    ivar(idcode) time(year) gvar(treatment_year) ///
    method(dripw) notyet
```

### Aggregation (estat commands)

See [csdid postestimation](https://github.com/friosavila/stpackages/blob/main/csdid/csdid_postestimation.sthlp) for the supported aggregation and pre-trend windows.

```stata
* Overall ATT
estat simple
matrix simple_att = r(table)
local att = simple_att[1,1]
local se = simple_att[2,1]

* By treatment cohort
estat group
csdid_plot

* By calendar time
estat calendar
csdid_plot

* Event study
estat event, window(-5 10) estore(cs_event)
csdid_plot, name(event_study, replace)

* Pre-trend test
estat pretrend, window(-5 -1)
```

### Sensitivity to Control Group

```stata
* Require verified never-treated controls for this comparison
quietly count if treat_year == 0 & !missing(outcome, id, year)
assert r(N) > 0
* Include those still awaiting treatment
csdid outcome, ivar(id) time(year) gvar(treat_year) method(dripw) notyet
estat simple
local att_notyet = r(table)[1,1]

csdid outcome, ivar(id) time(year) gvar(treat_year) method(dripw)
estat simple
local att_never = r(table)[1,1]

display "Not-yet: " `att_notyet' "  Never: " `att_never'
```

---

## did_multiplegt: de Chaisemartin and D'Haultfoeuille (2020)

Heterogeneity-robust estimator with built-in placebo tests and dynamic effects. Can handle treatment switchers. These examples use the [wrapper's legacy mode](https://github.com/Credible-Answers/did_multiplegt) for the original estimator. For the newer dynamic estimator use `did_multiplegt (dyn) outcome unit_id year treated, effects(5) placebo(3)` and inspect its own stored results.

### Syntax

```stata
did_multiplegt (old) outcome unit_id time_var treatment_var, ///
    [robust_dynamic] ///        // Robust SEs with dynamic effects
    [dynamic(#)] ///            // Number of post-treatment periods
    [placebo(#)] ///            // Number of pre-treatment placebo periods
    [breps(#)] ///              // Bootstrap replications for SEs
    [cluster(varname)] ///      // Cluster variable
    [controls(varlist)] ///     // Time-varying controls
    [trends_nonparam(varname)] ///  // Unit-specific nonparametric trends
    [jointtestplacebo] ///      // Joint test of all placebos
    [only_never_switchers]      // Restrict to absorbing treatment
```

### Basic Usage

```stata
did_multiplegt (old) price hospital_id year merged, ///
    robust_dynamic dynamic(5) placebo(3) breps(100) cluster(hospital_id)

* Results stored in e()
display "Instantaneous: " e(effect) " (" e(se_effect) ")"
forvalues k = 1/5 {
    display "Dynamic +`k': " e(dynamic_`k') " (" e(se_dynamic_`k') ")"
}
forvalues k = 1/3 {
    display "Placebo -`k': " e(placebo_`k') " (" e(se_placebo_`k') ")"
}
```

### Joint Placebo Test

```stata
did_multiplegt (old) price hospital_id year merged, ///
    robust_dynamic dynamic(5) placebo(3) breps(200) ///
    cluster(hospital_id) jointtestplacebo

display "Joint placebo p-value: " e(p_jointplacebo)
```

### Plotting Dynamic Effects

```stata
* Extract results and build dataset manually
preserve
clear
local n_placebo = 3
local n_dynamic = 5
set obs `= `n_placebo' + 1 + `n_dynamic''
generate period = _n - `n_placebo' - 1
generate estimate = .
generate se = .

forvalues k = 1/`n_placebo' {
    local row = `n_placebo' - `k' + 1
    replace estimate = e(placebo_`k') in `row'
    replace se = e(se_placebo_`k') in `row'
}
local row = `n_placebo' + 1
replace estimate = e(effect) in `row'
replace se = e(se_effect) in `row'
forvalues k = 1/`n_dynamic' {
    local row = `n_placebo' + 1 + `k'
    replace estimate = e(dynamic_`k') in `row'
    replace se = e(se_dynamic_`k') in `row'
}

generate ci_lower = estimate - 1.96 * se
generate ci_upper = estimate + 1.96 * se

twoway (scatter estimate period) (rcap ci_lower ci_upper period), ///
    xline(-0.5, lcolor(red) lpattern(dash)) yline(0) ///
    xtitle("Periods Relative to Treatment") ytitle("Effect") legend(off)
restore
```

### Saving Results

```stata
did_multiplegt (old) price hospital_id year merged, ///
    robust_dynamic dynamic(5) placebo(3) breps(100) ///
    cluster(hospital_id) save_results("did_multiplegt_output")
* Creates did_multiplegt_output.dta
```

---

## did_imputation: Borusyak, Jaravel, and Spiess (2021)

Impute untreated outcomes from pre-treatment and never-treated observations. [did_imputation](https://github.com/borusyak/did_imputation/blob/main/did_imputation.sthlp) expects a missing first treatment date for never-treated units. Inspect sample changes when using `autosample`.

### Syntax

```stata
did_imputation outcome unit_id time_var first_treat_var, ///
    [horizons(numlist)] ///     // Event times (e.g., 0/10)
    [pretrend(#)] ///           // Pre-treatment periods to test
    [autosample] ///            // Drop observations that cannot be imputed
    [minn(#)] ///               // Minimum effective treated sample size
    [controls(varlist)] ///     // Control variables (partialled out)
    [cluster(varname)] ///      // Cluster SEs
    [hetby(varname)]            // Effects by subgroup
```

### Basic Usage

```stata
did_imputation employed idcode year first_treatment, autosample
```

### Event Study

```stata
did_imputation employed idcode year first_treatment, ///
    horizons(0/10) pretrend(5) autosample cluster(idcode)

* Plot
event_plot, ///
    default_look stub_lag(tau#) stub_lead(pre#) together ///
    graph_opt(xtitle("Periods Since Treatment") ytitle("Effect") xlabel(-5(1)10))
```

### Pre-trend Testing

```stata
did_imputation employed idcode year first_treatment, ///
    horizons(0/10) pretrend(5) autosample cluster(idcode)

* Joint test of pre-treatment coefficients
test pre1 pre2 pre3 pre4 pre5
```

### Aggregation Types

```stata
* Cohort-specific effects
did_imputation employed idcode year first_treatment, hetby(treatment_year) autosample

* Calendar-time effects
did_imputation employed idcode year first_treatment, hetby(year) autosample
```

---

## Official Heterogeneous DiD Commands (Stata 18+)

Use [hdidregress and xthdidregress](https://www.stata.com/stata18/heterogeneous-difference-in-differences/) when the ATET may vary by cohort and time. Choose the estimator (`aipw`, `ipw`, `ra`, or `twfe`) immediately after the command name. The separate `didregress` and `xtdidregress` commands fit conventional DiD models.

### Usage

Choose one design. Here treatment is assigned by state, `treated` records current exposure, and `x1` and `x2` are predetermined covariates. The [postestimation commands](https://www.stata.com/manuals/causalhdidregresspostestimation.pdf) aggregate by exposure, cohort, or calendar time.

```stata
* Repeated cross-sections
hdidregress aipw (outcome x1) (treated x2), group(state) time(year)

* Alternatively, panel data with one row per person-year
xtset person_id year
xthdidregress aipw (outcome x1) (treated x2), group(state)

* After either model
estat aggregation, dynamic graph
estat aggregation, cohort
estat aggregation, time
estat atetplot
```

---

## eventstudyinteract: Sun and Abraham (2021)

The [interaction-weighted estimator](https://github.com/lsun20/EventStudyInteract/blob/main/eventstudyinteract.sthlp) interacts relative-time indicators with cohorts internally. Supply one dummy per relative period.

```stata
ssc install eventstudyinteract

* first_treatment is missing for verified never-treated controls
generate byte never_treated = missing(first_treatment)
generate rel_time = year - first_treatment
* Pool extreme periods in the endpoints. Omit -1.
replace rel_time = max(-5, min(rel_time, 10)) if !missing(rel_time)
forvalues k = 5(-1)2 {
    generate byte pre`k' = (rel_time == -`k')
}
forvalues k = 0/10 {
    generate byte post`k' = (rel_time == `k')
}

eventstudyinteract outcome pre5-pre2 post0-post10, ///
    absorb(unit_id year) cohort(first_treatment) ///
    control_cohort(never_treated) vce(cluster unit_id)

event_plot e(b_iw)#e(V_iw), stub_lag(post#) stub_lead(pre#) default_look ///
    graph_opt(xtitle("Event Time") ytitle("Effect"))
```

---

## Stacked Event Study (Manual)

Stack separate datasets per cohort, each with its own never-treated control group.

```stata
levelsof treatment_year if treatment_year > 0 & !missing(treatment_year), local(cohorts)
tempfile stacked
local first = 1

foreach cohort of local cohorts {
    preserve
    keep if treatment_year == `cohort' | treatment_year == 0
    generate stack_cohort = `cohort'
    generate stack_reltime = year - `cohort'

    if `first' {
        save `stacked', replace
        local first = 0
    }
    else {
        append using `stacked'
        save `stacked', replace
    }
    restore
}

use `stacked', clear
egen stack_id = group(unit_id stack_cohort)
* Keep controls at zero and pool endpoints. Omit -1 for treated units.
replace stack_reltime = max(-5, min(stack_reltime, 10))
forvalues k = 5(-1)2 {
    generate lead`k' = treatment_year == stack_cohort & (stack_reltime == -`k')
}
forvalues k = 0/10 {
    generate lag`k' = treatment_year == stack_cohort & (stack_reltime == `k')
}

reghdfe outcome lead* lag*, absorb(stack_id stack_cohort#year) vce(cluster unit_id)
```

---

## When to Use Each Package

| Scenario | Package | Why |
|----------|---------|-----|
| Common adoption date | Conventional DiD / TWFE | Compare exposed and unexposed changes |
| Flexible aggregation needed | `csdid` | Group, calendar, event study aggregations |
| Built-in placebos + dynamics | `did_multiplegt` | Comprehensive diagnostics |
| Imputation from untreated observations | `did_imputation` | Explicit untreated outcome model |
| Official Stata 18+ heterogeneous DiD | `hdidregress` / `xthdidregress` | Integrated post-estimation |
| Cohort-specific event studies | `eventstudyinteract` | Transparent weights |
| Teaching / transparency | Stacked event study | Easy to explain |

**Decision rule:** For staggered adoption, select a heterogeneity-robust method appropriate to the design. When comparing against TWFE, document differences in target effects, samples, weights, and assumptions.

---

## Event Study Setup

```stata
* Relative time for treated units. For wider windows, pool endpoints first.
assert !missing(treatment_year, year)
generate event_time = year - treatment_year if treatment_year > 0
assert inrange(event_time, -10, 10) if treatment_year > 0

* Event time dummies (omit -1 as reference)
forvalues k = 10(-1)2 {
    generate lead`k' = (event_time == -`k')
}
forvalues k = 0/10 {
    generate lag`k' = (event_time == `k')
}
```

**GOTCHA — event-study interaction syntax:**
- Stata factor variables require nonnegative integer levels. Use explicit lead/lag dummies, or shift the event clock and base category together.
- For a common treatment date and calendar-year indicators, use `ib2009.year##i.ever_treated` if adoption is in 2010. Include untreated controls in the sample.
- Keep all relative-time dummies at zero for never-treated controls. Choose the endpoint rule before creating dummies to avoid including distant periods in the reference category.

### Binning Distant Endpoints

```stata
* Alternative to the window assertion above, before creating leads and lags
replace event_time = max(-10, min(event_time, 10)) if !missing(event_time)
```

### Testing Pre-Trends

```stata
* Joint test of all pre-treatment coefficients
test lead10 lead9 lead8 lead7 lead6 lead5 lead4 lead3 lead2

* Or after csdid:
estat pretrend, window(-5 -1)
```

---

## Standard Errors and Clustering

**General rule:** Cluster at the level of treatment assignment or higher.

### By Package

```stata
* csdid: auto-clusters at ivar() level; wild bootstrap available
csdid outcome, ivar(id) time(year) gvar(g) wboot rseed(12345)

* did_multiplegt: explicit cluster + bootstrap reps
did_multiplegt (old) outcome id year treat, breps(200) cluster(state_id)

* did_imputation: cluster option
generate first_treatment = g if g > 0
did_imputation outcome id year first_treatment, autosample cluster(id)

* didregress: standard vce()
didregress (outcome) (treat), group(id) time(year) vce(cluster state_id)
```

### Few Clusters (< 30)

```stata
* Wild cluster bootstrap (install boottest)
ssc install boottest
reghdfe outcome treatment, absorb(unit_id year) cluster(state_id)
boottest treatment, cluster(state_id) boottype(wild) reps(9999) seed(12345)
```

### Two-Way Clustering

```stata
reghdfe outcome treatment, absorb(unit_id year) vce(cluster state_id year)
```

---

## Side-by-Side Comparison of All Estimators

```stata
* 1. TWFE
reghdfe outcome treated x1 x2, absorb(unit_id year) cluster(unit_id)
local est1 = _b[treated]

* 2. Callaway-Sant'Anna
csdid outcome x1 x2, ivar(unit_id) time(year) gvar(treatment_year) method(dripw) notyet
estat simple
local est2 = r(table)[1,1]

* 3. did_multiplegt
did_multiplegt (old) outcome unit_id year treated, robust_dynamic breps(100) cluster(unit_id)
local est3 = e(effect)

* 4. did_imputation
did_imputation outcome unit_id year first_treatment, autosample cluster(unit_id)
local est4 = _b[tau]

* 5. Official panel command (Stata 18+). Inspect cohort and exposure effects.
xtset unit_id year
xthdidregress aipw (outcome x1 x2) (treated x1 x2), group(unit_id)
estat aggregation, dynamic

* Compare
display "TWFE: " `est1'
display "CS:   " `est2'
display "DM:   " `est3'
display "DI:   " `est4'
```

---

## Complete Workflow Template (csdid)

```stata
clear all
set seed 98765

use "your_data.dta", clear

* 1. TWFE baseline
reghdfe outcome treated covars, absorb(unit_id year) vce(cluster unit_id)
local twfe = _b[treated]

* 2. Bacon decomposition
xtset unit_id year
bacondecomp outcome treated, ddetail

* 3. Main estimation
csdid outcome covars, ivar(unit_id) time(year) gvar(treatment_year) ///
    method(dripw) notyet

* 4. Aggregations
estat simple                              // Overall ATT
estat group                               // By cohort
estat event, window(-5 10) estore(es)     // Event study

* 5. Plot the event aggregation before running a new postestimation command
csdid_plot, name(event_study, replace)
estat pretrend, window(-5 -1)

* 6. Robustness: never-treated controls, if present in the sample
quietly count if treatment_year == 0 & !missing(outcome, covars, unit_id, year)
if r(N) > 0 {
    csdid outcome covars, ivar(unit_id) time(year) gvar(treatment_year) ///
        method(dripw)
    estat simple
}

* 7. Robustness: alternative methods
csdid outcome covars, ivar(unit_id) time(year) gvar(treatment_year) ///
    method(reg) notyet
estat simple

csdid outcome covars, ivar(unit_id) time(year) gvar(treatment_year) ///
    method(ipw) notyet
estat simple
```

## Pre-Publication Checklist

- [ ] Assess pre-trends visually and with `estat pretrend`. Nonrejection cannot establish parallel trends.
- [ ] Show event study plot
- [ ] Report Goodman-Bacon decomposition (if staggered)
- [ ] Use at least one heterogeneity-robust estimator
- [ ] Report treatment effect dynamics
- [ ] Cluster standard errors at treatment level
- [ ] Check robustness to control group choice (not-yet vs never)
- [ ] Report number of treated/control units and cohort sizes
