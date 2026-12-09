"""Experiment Lab: plan an A/B test's sample size, power and runtime."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from experiment_lab import Inputs, PlanError, achieved_power, plan, window_check

st.set_page_config(page_title="Experiment Lab", page_icon=":material/science:", layout="wide")

ROOT = Path(__file__).parent
BLUE, GRAY, LINE = "#0071e3", "#86868b", "#e8e8ed"

st.markdown("""
<style>
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp li, .stApp div {
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display",
               "Helvetica Neue", "Inter", Arial, sans-serif !important;
  -webkit-font-smoothing: antialiased;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1180px; padding-top: 2.6rem; padding-bottom: 4rem; }
h1, h2, h3 { letter-spacing: -0.02em; color: #1d1d1f; }
.hero h1 { font-size: 3rem; font-weight: 700; line-height: 1.05; margin: 0 0 .4rem; padding: 0; }
.hero p { font-size: 1.25rem; color: #6e6e73; margin: 0 0 2rem; max-width: 640px; }
.eyebrow { font-size: .8rem; font-weight: 600; color: #6e6e73; margin: 1.6rem 0 .5rem; }
.eyebrow:first-child { margin-top: 0; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 14px; }
.stat { background: #fff; border-radius: 18px; padding: 18px 20px; box-shadow: 0 1px 3px rgba(0,0,0,.04); }
.stat .label { font-size: .82rem; color: #6e6e73; }
.stat .value { font-size: 2.3rem; font-weight: 600; letter-spacing: -0.03em; color: #1d1d1f; line-height: 1.15; }
.stat .unit { font-size: .82rem; color: #86868b; }
.note { background: #fff; border-radius: 18px; padding: 16px 20px; margin-bottom: 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,.04); font-size: .95rem; color: #1d1d1f; line-height: 1.45; }
.pill { display: inline-block; font-size: .78rem; font-weight: 600; padding: 3px 10px;
        border-radius: 999px; margin-bottom: 8px; }
.ok  { background: #e3f5e8; color: #1d7a3a; }
.bad { background: #fff1e0; color: #b25000; }
.fine { font-size: .8rem; color: #86868b; line-height: 1.45; margin-top: 4px; }
[data-testid="stIconMaterial"] { font-family: "Material Symbols Rounded" !important; }
.st-key-inputs_card, .st-key-chart_card { background: #fff; border-radius: 18px !important; border-color: #e8e8ed !important; }
[data-testid="stExpander"] details { background: #fff; border-radius: 18px; }
div[data-testid="stDownloadButton"] button { border-radius: 980px; padding: 6px 18px; }
</style>
""", unsafe_allow_html=True)

# label: (name, metric, baseline, lift %, daily traffic, min window, decision window, sd)
PRESETS = {
    "Onboarding conversion": ("Improve onboarding conversion", "binary", 10.0, 10.0, 5000, 7, 14, 20.0),
    "Feed discovery": ("Increase discovery-to-signup conversion", "binary", 3.2, 2.0, 2_000_000, 14, 14, 20.0),
    "Checkout revenue": ("Increase checkout revenue per eligible user", "continuous", 24.0, 5.0, 3000, 7, 14, 45.0),
    "Creator uploads": ("Improve first upload completion", "binary", 8.0, 5.0, 350, 7, 28, 20.0),
}
FIELDS = ("name", "metric", "base", "lift", "traffic", "cycle", "budget", "sd")


def load_preset():
    values = PRESETS.get(st.session_state.preset)
    if values:
        st.session_state.update(dict(zip(FIELDS, values)))
        st.session_state.update(arms=1, alpha=5.0, power=80.0, rho=0.0, correction="Bonferroni")


def mark_custom():
    st.session_state.preset = "Custom"


if "name" not in st.session_state:
    st.session_state.preset = "Onboarding conversion"
    load_preset()

st.markdown("""
<div class="hero">
  <h1>Experiment Lab</h1>
  <p>Know how many users your A/B test needs, and how long it will run, before you commit traffic.</p>
</div>
""", unsafe_allow_html=True)

left, right = st.columns([1, 1.35], gap="large")

with left, st.container(border=True, key="inputs_card"):
    st.markdown('<div class="eyebrow">Scenario</div>', unsafe_allow_html=True)
    st.selectbox("Start from an example", list(PRESETS) + ["Custom"], key="preset", on_change=load_preset)
    st.text_input("Experiment name", key="name")

    st.markdown('<div class="eyebrow">Metric</div>', unsafe_allow_html=True)
    st.segmented_control("Metric type", ["binary", "continuous"], key="metric", on_change=mark_custom,
                         format_func=lambda m: "Conversion rate" if m == "binary" else "Average value",
                         label_visibility="collapsed")
    if st.session_state.metric is None:
        st.session_state.metric = "binary"
    binary = st.session_state.metric == "binary"
    c1, c2 = st.columns(2)
    c1.number_input("Baseline conversion (%)" if binary else "Baseline mean",
                    min_value=0.0, step=0.1, key="base", on_change=mark_custom)
    c2.number_input("Lift to detect (%)", min_value=0.0, step=0.5, key="lift", on_change=mark_custom,
                    help="Smallest relative change worth detecting. A 10% lift on a 10% baseline means 10% → 11%.")
    if not binary:
        st.number_input("Standard deviation", min_value=0.0, step=1.0, key="sd", on_change=mark_custom)

    st.markdown('<div class="eyebrow">Traffic</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.number_input("Eligible users per day", min_value=1, step=100, key="traffic", on_change=mark_custom)
    c2.number_input("Treatment arms", min_value=1, max_value=20, step=1, key="arms", on_change=mark_custom,
                    help="Variants tested against one control.")
    c1, c2 = st.columns(2)
    c1.number_input("Minimum run (days)", min_value=1, step=1, key="cycle", on_change=mark_custom,
                    help="Run at least this long to cover weekly cycles, even if traffic fills the sample sooner.")
    c2.number_input("Decision deadline (days)", min_value=1, max_value=3650, step=1, key="budget",
                    on_change=mark_custom)

    st.markdown('<div class="eyebrow">Statistics</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.number_input("Significance level α (%)", min_value=0.01, max_value=49.99, step=0.5, key="alpha",
                    on_change=mark_custom)
    c2.number_input("Power (%)", min_value=50.01, max_value=99.98, step=5.0, key="power", on_change=mark_custom)
    c1, c2 = st.columns(2)
    c1.selectbox("Multiple-arm correction", ["Bonferroni", "None"], key="correction", on_change=mark_custom)
    c2.number_input("CUPED correlation ρ", min_value=0.0, max_value=0.95, step=0.05, key="rho",
                    on_change=mark_custom,
                    help="Expected correlation between each user's pre-experiment and in-experiment metric. "
                         "Variance shrinks by a factor of 1 − ρ².")

s = st.session_state
inputs = Inputs(metric=s.metric, base=float(s.base), lift=float(s.lift), traffic=int(s.traffic),
                arms=int(s.arms), alpha=s.alpha / 100, power=s.power / 100,
                correction="bonf" if s.correction == "Bonferroni" else "none",
                rho=float(s.rho), cycle=int(s.cycle), sd=float(s.sd))

with right:
    try:
        r = plan(inputs)
    except PlanError as err:
        st.error(str(err))
        st.stop()

    st.markdown(f"""
    <div class="stats">
      <div class="stat"><div class="label">Per arm</div><div class="value">{r.n:,}</div><div class="unit">users</div></div>
      <div class="stat"><div class="label">Total</div><div class="value">{r.total:,}</div><div class="unit">in {inputs.arms + 1} groups</div></div>
      <div class="stat"><div class="label">Runtime</div><div class="value">{r.days:,}</div><div class="unit">days</div></div>
    </div>
    """, unsafe_allow_html=True)

    verdict, reason = window_check(inputs, r, int(s.budget))
    fits = verdict.startswith("Fits")
    if binary:
        effect = f"{inputs.base:g}% → {inputs.base * (1 + inputs.lift / 100):.3g}%"
    else:
        effect = f"{inputs.base:g} → {inputs.base * (1 + inputs.lift / 100):.4g}"
    st.markdown(f"""
    <div class="note">
      <span class="pill {'ok' if fits else 'bad'}">{verdict}</span><br>
      {reason}<br><br>
      If the true effect is <b>{effect}</b>, this design detects it <b>{s.power:g}%</b> of the time.
      If there is no effect, each comparison has a <b>{r.alpha_per_comparison * 100:.3g}%</b> false-positive rate.
      Analyze once, at the planned end. Stopping early because a result looks significant inflates false positives.
    </div>
    """, unsafe_allow_html=True)

    notes = []
    if inputs.correction == "none" and inputs.arms > 1:
        notes.append("Without a correction, the chance of at least one false positive grows with each arm.")
    if r.sparse:
        notes.append("Expected event counts are low, so the normal approximation may be unreliable.")
    notes.append("Assumes steady daily traffic and that each user is counted once.")
    st.markdown(f'<div class="fine">{" ".join(notes)}</div>', unsafe_allow_html=True)

    st.markdown('<div class="eyebrow">Power by sample size</div>', unsafe_allow_html=True)
    with st.container(border=True, key="chart_card"):
        ns = [max(1, r.n * 2 * i / 120) for i in range(121)]
        curve = pd.DataFrame({"Users per arm": ns, "Power": [achieved_power(inputs, n) for n in ns]})
        axis = dict(grid=True, gridColor=LINE, domain=False, ticks=False, labelColor=GRAY,
                    titleColor=GRAY, titleFontWeight="normal", labelFontSize=11, titleFontSize=11)
        line = alt.Chart(curve).mark_line(strokeWidth=2.5, color=BLUE).encode(
            x=alt.X("Users per arm:Q", title="Users per arm", axis=alt.Axis(format="~s", **axis)),
            y=alt.Y("Power:Q", title="Power", axis=alt.Axis(format="%", tickCount=5, **axis), scale=alt.Scale(domain=[0, 1])),
            tooltip=[alt.Tooltip("Users per arm:Q", format=",.0f"), alt.Tooltip("Power:Q", format=".1%")])
        guide = dict(strokeDash=[4, 4], color="#aeaeb2", strokeWidth=1)
        target = alt.Chart(pd.DataFrame({"y": [inputs.power]})).mark_rule(**guide).encode(y=alt.Y("y:Q", title="Power"))
        needed = alt.Chart(pd.DataFrame({"x": [r.n]})).mark_rule(**guide).encode(x=alt.X("x:Q", title="Users per arm"))
        dot = alt.Chart(pd.DataFrame({"x": [r.n], "y": [achieved_power(inputs, r.n)]})).mark_circle(
            size=80, color=BLUE, opacity=1).encode(x=alt.X("x:Q", title="Users per arm"), y=alt.Y("y:Q", title="Power"))
        chart = (line + target + needed + dot).properties(height=240, background="#ffffff").configure_view(stroke=None)
        st.altair_chart(chart, width="stretch")

        horizon = st.slider("What if you stop on day…", 1, max(60, int(s.budget), r.days), int(s.budget))
        per_arm = horizon * inputs.traffic // (inputs.arms + 1)
        if per_arm >= 2:
            msg = f"By day {horizon}, about **{per_arm:,}** users per arm → **{achieved_power(inputs, per_arm):.0%}** power."
        else:
            msg = f"By day {horizon}, too few users to estimate power."
        if horizon < inputs.cycle:
            msg += f" That's before the {inputs.cycle}-day minimum run."
        st.markdown(msg)

    st.markdown('<div class="eyebrow">Compare designs</div>', unsafe_allow_html=True)
    cuped = ("Without CUPED", inputs.with_(rho=0.0)) if inputs.rho > 0 else ("With CUPED (ρ = 0.5)", inputs.with_(rho=0.5))
    rows = [("This design", inputs), cuped,
            ("90% power", inputs.with_(power=0.9)), ("Half the lift", inputs.with_(lift=inputs.lift / 2))]
    table = []
    for label, q in rows:
        z = plan(q)
        table.append({"Design": label, "Users per arm": z.n, "Days": z.days})
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch",
                 column_config={"Users per arm": st.column_config.NumberColumn(format="localized"),
                                "Days": st.column_config.NumberColumn(format="localized")})

    name = s.name
    if name[:1] in ("=", "+", "-", "@", "\t", "\r"):
        name = "'" + name  # stop spreadsheets reading the name as a formula
    export = {"name": name, **{k: getattr(inputs, k) for k in inputs.__dataclass_fields__},
              "decision_deadline_days": int(s.budget), "users_per_arm": r.n, "total_users": r.total,
              "runtime_days": r.days, "alpha_per_comparison": r.alpha_per_comparison}
    csv = pd.DataFrame(export.items(), columns=["field", "value"]).to_csv(index=False).encode("utf-8")
    st.download_button("Export plan (CSV)", csv, "experiment-plan.csv", "text/csv")

st.write("")
with st.expander("How it's calculated"):
    st.markdown((ROOT / "docs" / "methodology.md").read_text(encoding="utf-8"))
