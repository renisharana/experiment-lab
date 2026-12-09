"""Experiment Lab: plan A/B test sample size, power and runtime."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from experiment_lab import Inputs, PlanError, achieved_power, plan, window_check

st.set_page_config(page_title="Experiment Lab", page_icon="🧪", layout="wide")

# name, metric, baseline, lift %, daily traffic, min window, decision window, sd
PRESETS = {
    "Onboarding conversion": ("Improve onboarding conversion", "binary", 10.0, 10.0, 5000, 7, 14, 20.0),
    "Feed discovery": ("Increase discovery-to-signup conversion", "binary", 3.2, 2.0, 2_000_000, 14, 14, 20.0),
    "Checkout revenue": ("Increase checkout revenue per eligible user", "continuous", 24.0, 5.0, 3000, 7, 14, 45.0),
    "Creator uploads": ("Improve first upload completion", "binary", 8.0, 5.0, 350, 7, 28, 20.0),
}
FIELDS = ("name", "metric", "base", "lift", "traffic", "cycle", "budget", "sd")


def load_preset():
    choice = st.session_state.preset
    if choice in PRESETS:
        for key, value in zip(FIELDS, PRESETS[choice]):
            st.session_state[key] = value
        st.session_state.update(arms=1, alpha=5.0, power=80.0, rho=0.0, correction="Bonferroni")


if "name" not in st.session_state:
    st.session_state.preset = "Onboarding conversion"
    load_preset()

st.title("🧪 Experiment Lab")
st.caption("Estimate how many users an A/B test needs and how long it will take, "
           "before you commit traffic.")

left, right = st.columns([1, 1.4], gap="large")

with left:
    st.subheader("Design")
    st.selectbox("Example scenario", list(PRESETS) + ["Custom"], key="preset", on_change=load_preset)
    st.text_input("Experiment name", key="name")
    st.selectbox("Metric type", ["binary", "continuous"], key="metric",
                 format_func=lambda m: "Conversion rate" if m == "binary" else "Continuous (e.g. revenue)")
    binary = st.session_state.metric == "binary"
    c1, c2 = st.columns(2)
    c1.number_input("Baseline conversion (%)" if binary else "Baseline mean",
                    min_value=0.0, step=0.1, key="base")
    c2.number_input("Minimum detectable lift (relative %)", min_value=0.0, step=0.5, key="lift")
    if not binary:
        st.number_input("Standard deviation", min_value=0.0, step=1.0, key="sd")
    c1, c2 = st.columns(2)
    c1.number_input("Eligible users per day", min_value=1, step=100, key="traffic")
    c2.number_input("Treatment arms", min_value=1, max_value=20, step=1, key="arms")
    c1, c2 = st.columns(2)
    c1.number_input("Significance level α (%)", min_value=0.01, max_value=49.99, step=0.5, key="alpha")
    c2.number_input("Power (%)", min_value=50.01, max_value=99.98, step=5.0, key="power")
    c1, c2 = st.columns(2)
    c1.selectbox("Multiple-comparison correction", ["Bonferroni", "None"], key="correction")
    c2.number_input("CUPED correlation (ρ)", min_value=0.0, max_value=0.95, step=0.05, key="rho",
                    help="Assumed correlation between pre-period and experiment metric.")
    c1, c2 = st.columns(2)
    c1.number_input("Minimum observation window (days)", min_value=1, step=1, key="cycle")
    c2.number_input("Decision window (days)", min_value=1, max_value=3650, step=1, key="budget")

s = st.session_state
inputs = Inputs(metric=s.metric, base=float(s.base), lift=float(s.lift), traffic=int(s.traffic),
                arms=int(s.arms), alpha=s.alpha / 100, power=s.power / 100,
                correction="bonf" if s.correction == "Bonferroni" else "none",
                rho=float(s.rho), cycle=int(s.cycle), sd=float(s.sd))

with right:
    st.subheader("Plan")
    try:
        r = plan(inputs)
    except PlanError as err:
        st.error(str(err))
        st.stop()

    m1, m2, m3 = st.columns(3)
    m1.metric("Users per arm", f"{r.n:,}")
    m2.metric("Total users", f"{r.total:,}")
    m3.metric("Calendar days", f"{r.days:,}")

    verdict, reason = window_check(inputs, r, int(s.budget))
    (st.success if "Fits" in verdict else st.warning)(f"**{verdict}.** {reason}")
    st.info(f"With no true effect, each comparison has a {r.alpha_per_comparison * 100:.3g}% "
            f"false-positive threshold. At the specified lift, target power is {s.power:g}%. "
            "Evaluate once at the planned endpoint; don't stop early on significance.")

    warnings = []
    if inputs.correction == "none" and inputs.arms > 1:
        warnings.append("Unadjusted comparisons do not control family-wise false positives.")
    if r.sparse:
        warnings.append("Low expected event counts; the normal approximation may be unreliable.")
    warnings.append("Duration assumes stable eligible traffic and no repeated-user inflation.")
    st.caption(" ".join(warnings))

    st.markdown("**Power curve**")
    ns = [max(1, r.n * 2 * i / 100) for i in range(101)]
    curve = pd.DataFrame({"Users per arm": ns, "Power": [achieved_power(inputs, n) for n in ns]})
    line = alt.Chart(curve).mark_line(strokeWidth=3, color="#247c66").encode(
        x=alt.X("Users per arm:Q", axis=alt.Axis(format=",.0f")),
        y=alt.Y("Power:Q", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
        tooltip=[alt.Tooltip("Users per arm:Q", format=",.0f"), alt.Tooltip("Power:Q", format=".1%")])
    target = alt.Chart(pd.DataFrame({"y": [inputs.power]})).mark_rule(strokeDash=[5, 5], color="#9ba9a5").encode(y="y:Q")
    needed = alt.Chart(pd.DataFrame({"x": [r.n]})).mark_rule(strokeDash=[5, 5], color="#9ba9a5").encode(x="x:Q")
    st.altair_chart(line + target + needed, width="stretch")

    horizon = st.slider("Explore power if you stop at day…", 1, max(60, int(s.budget)), int(s.budget))
    per_arm = horizon * inputs.traffic // (inputs.arms + 1)
    msg = (f"{achieved_power(inputs, per_arm):.1%} estimated power with {per_arm:,} users per arm."
           if per_arm >= 2 else "Too few users to estimate power.")
    if horizon < inputs.cycle:
        msg += " This falls short of the minimum observation window."
    st.write(msg)

    st.markdown("**Compare designs**")
    rows = [("Selected design", inputs), ("Without CUPED", inputs.with_(rho=0.0)),
            ("90% power", inputs.with_(power=0.9)), ("Half the detectable lift", inputs.with_(lift=inputs.lift / 2))]
    table = []
    for label, q in rows:
        z = plan(q)
        table.append({"Design": label, "Users per arm": f"{z.n:,}", "Days": f"{z.days:,}"})
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")

    name = s.name
    if name[:1] in ("=", "+", "-", "@", "\t", "\r"):
        name = "'" + name  # block spreadsheet formula injection
    export = {"name": name, **{k: getattr(inputs, k) for k in inputs.__dataclass_fields__},
              "decision_window_days": int(s.budget), "users_per_arm": r.n, "total_users": r.total,
              "days": r.days, "alpha_per_comparison": r.alpha_per_comparison}
    csv = pd.DataFrame(export.items(), columns=["field", "value"]).to_csv(index=False).encode("utf-8")
    st.download_button("Export plan as CSV", csv, "experiment-plan.csv", "text/csv")

with st.expander("Methodology and limitations"):
    st.markdown((Path(__file__).parent / "docs" / "methodology.md").read_text(encoding="utf-8"))
