# Errata

## 2026-12-31: the policy rule's natural rate of unemployment, read for 2036

Affected: `macro.policy_rule` run on live data **with no `as_of` date**, on every
surface, in packages `1.0.0a2` to `1.0.0`, with the profiles that bind
`us.unemployment.noncyclical_rate` (`default` and `us_spf`). Corrected in package
`1.1.0`. The model's formula and version did not change, and a run with `as_of`,
or on your own inputs, was right.

With no date, a binding reads its series' last observation. The Congressional
Budget Office's noncyclical rate of unemployment is a projection that runs ten
years ahead, so the rule set today's unemployment against the natural rate of
2036. On the data of 2026-12-30 it read 4.163% where the fourth quarter of 2026
is 4.388%, and the balanced-approach rule prescribed 5.54% where it prescribes
5.99% (the Taylor 1993 rule, 5.38% where it prescribes 5.60%).

A binding that reads one period now takes, with no date, the period that contains
the day the data was read. Its record in the manifest names that day and the
observation used. To repeat an earlier result, pass the natural rate it recorded
as an input.

## 2026-12-22: Svensson fits that stopped in the wrong valley (#149)

Affected: version 1 of `fixed_income.curve_fitting`, in packages `1.0.0a2` to
`1.0.0`. Corrected in package `1.1.0.dev1`, version 2 of the model. Its
permanent id is unchanged.

The `fit` calculation scores a fixed grid of decays and refines the best
points jointly. Version 1 refined the eight best. For some Svensson curves
those eight lie side by side in one valley of the sum of squares while the
curve's own decays lie in another; a refinement from the first valley stops at
its floor, so the fit returned that floor, with no warning. A fit to the
noise-free yields of a Svensson curve with two identifiable humps could then
miss those yields: 10 of 20,000 such curves drawn in a survey, by 5.5e-6 to
2.7e-4 (up to 2.7 basis points).

For the zero yields of `beta0 = 0`, `beta1 = 0.0078125`, `beta2 = 0.01`,
`beta3 = 0.03125`, `tau1 = 0.3125` and `tau2 = 7.375` at 0.25, 0.5, 1, 2, 3, 5,
7, 10, 20 and 30 years, version 1 returned fitted yields up to 1.6e-4 from the
yields it was given, with an `rmse` of 7.0e-5. Version 2 returns them to within
1e-16, with an `rmse` below 1e-17: a curve of the fitted form has a residual
of zero, so a least-squares fit must return its yields.

Version 2 also starts from up to eight of the grid's basins, the points no
worse than every neighbour on the grid, where they are not among the eight
best. It keeps version 1's starts and their order, so a fit returns version
1's answer unless a new start reaches a lower sum of squares. `evaluations`
counts the added starts (its upper bound moves from 8528 to 10144) and a fit
takes longer: half as long again on the survey's curves (0.09 s to 0.14 s),
and up to two and a half times on the longest. Version 2 recovered every one
of the survey's 20,000 curves to within 1e-7.

A regression golden case (the curve above), a test of ten curves version 1
missed and the model's property test, which now pins the issue's curve, guard
the correction. See
[issue #149](https://github.com/pyeconomics-dev/pyeconomics/issues/149).

## 2026-10-14: IRR roots at inclusive bracket endpoints (#85)

Affected: version 1 of `foundations.time_value`,
`corporate.capital_budgeting` and `performance.return_measurement`, including
package `1.0.0a1`. Corrected in package `1.0.0a2.dev1`, version 2 of those
models. Their permanent ids are unchanged.

Version 1 could return null/no_root_in_range for an IRR at the inclusive
bounds -0.99 or 10.0. Version 2 recognizes these roots; permanent model ids
and the smallest-root selection policy are unchanged. The one-period cash
flows `[-100, 1]` and `[-1000000, 11000000]` give -0.99 and 10.0 respectively
from the identity `r = final_receipt / initial_outlay - 1`. Log-scaled NPV
evaluation had rounded the endpoint away from zero. The correction accepts
an endpoint only when local evaluations certify a root within the existing
rate tolerance; roots materially outside the bracket stay refused.

Regression golden cases, rescaling tests and a property test over chosen
rates including both bounds guard the correction. See
[issue #85](https://github.com/pyeconomics-dev/pyeconomics/issues/85).

## 2026-10-12: US 30/360 long first-period accrual (#89)

Affected: package `1.0.0a1.dev1`; version 1 of `fixed_income.bond_pricing`,
`fixed_income.duration`, and `fixed_income.convexity`. Corrected in package
`1.0.0a1.dev2`, version 2 of those models. Their permanent ids are unchanged.

Long first periods were split at a notional coupon date for all day counts.
US 30/360 endpoint adjustments are not always additive across that date, so
this could change the first coupon, accrued interest, discount times, prices,
solved yields and duration/convexity, including calculations off a spot curve.
The correction measures each 30/360 accrual interval as a whole and retains
the reference-period split required by ACT/ACT ICMA.

For a zero-coupon annual bond issued 1993-05-30, settling 1994-05-31 and
maturing 1995-04-15 under US 30/360 at a 5% yield, Macaulay duration was
0.8722222222222222 years and full price was 95.83369261359005. Correct values
are 0.875 years and 95.8207053225834. The whole period is 675/360 years and
the elapsed accrual is 360/360, leaving 315/360 years. These values agree
with QuantLib 1.43's
[US day counter](https://github.com/lballabio/QuantLib/blob/v1.43/ql/time/daycounters/thirty360.cpp)
and [stepwise discount timing](https://github.com/lballabio/QuantLib/blob/v1.43/ql/cashflows/cashflows.cpp).
Deterministic oracle tests and independent golden cases guard the correction;
see [issue #89](https://github.com/pyeconomics-dev/pyeconomics/issues/89).

Report an incorrect model result using the
[bug report form](https://github.com/pyeconomics-dev/pyeconomics/issues/new?template=bug.yml).
Include the model id and version, inputs, expected output with a public source
and locator, actual output, and the package version. Remove private data and
credentials before sharing an example or manifest.

A model error receives the `model-error` label and High severity. The correction
includes a regression golden case and a public erratum describing affected
versions, the incorrect behavior and the corrected result. Permanent model ids
stay unchanged; the model version and changelog record the correction.
