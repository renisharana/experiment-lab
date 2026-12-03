# Statistical methodology

Fixed-horizon two-sided tests, equal allocation, independent users. Binary planning uses standard two-proportion normal approximation; continuous planning uses equal variance normal approximation. For binary rates p0 and p1, pooled p=(p0+p1)/2, v0=2*p*(1-p), v1=p0*(1-p0)+p1*(1-p1). Per-arm n=ceil((z_(1-alpha/2)*sqrt(v0)+z_power*sqrt(v1))^2/(p1-p0)^2). CUPED scales both variance terms by 1-rho^2, an assumed common variance reduction, not a fitted adjustment. Bonferroni uses alpha/k for k treatment-v-control comparisons. Days=max(minimum window, ceil(total sample / daily unique eligible users)). Power curves use the corresponding normal approximation, including both tails. No causal inference from observed experiment data, sequential inference, cluster randomization, attrition, metric maturation, or actual covariate fitting. Normal approximations may be unreliable for sparse events.

References: Deng et al. (2013), Improving the Sensitivity of Online Controlled Experiments by Utilizing Pre-Experiment Data (CUPED); standard two-sample normal-approximation power calculations and Bonferroni inequality.

