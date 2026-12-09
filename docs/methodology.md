**Design assumed.** A fixed-horizon, two-sided test. Users are independent and split equally between one control and *k* treatment arms. The test is analyzed once, at the planned end.

**Conversion metrics.** For a baseline rate *p₀* and target *p₁ = p₀(1 + lift)*, with pooled rate *p̄ = (p₀ + p₁)/2*:

- *v₀ = 2p̄(1 − p̄)* and *v₁ = p₀(1 − p₀) + p₁(1 − p₁)*
- Users per arm *n = ⌈(z₁₋α/₂·√v₀ + z_power·√v₁)² / (p₁ − p₀)²⌉*

**Average-value metrics.** The same formula with *v₀ = v₁ = 2σ²* and an effect of *baseline × lift*.

**CUPED.** Both variance terms are multiplied by *1 − ρ²*, where ρ is the assumed correlation between a user's pre-experiment and in-experiment values. This is a planning assumption, not a fitted adjustment.

**Multiple arms.** With Bonferroni, each treatment-vs-control comparison uses α/*k*.

**Runtime.** *Days = max(minimum run, ⌈total users ÷ eligible users per day⌉)*.

**Power curve.** Achieved power at *n* users per arm, counting both tails of the test.

**Not covered.** Sequential or early-stopping designs, cluster randomization, attrition, metrics that take time to mature, and fitted covariate adjustment. The normal approximation can be unreliable when expected event counts are small.

*Reference:* Deng, Xu, Kohavi & Walker (2013), "Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data."
