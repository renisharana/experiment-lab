# Experiment Lab

Estimate how many users an A/B test needs and how long enrollment will take. Product managers and growth analysts can compare designs before committing traffic to an experiment.

**[Open the live app](https://experiment-lab-renisha.vercel.app)**

The live app in `web/` runs entirely in the browser; `web/engine.js` is a port of the Python engine, checked against it on the examples below. The original Streamlit version is `app.py`.

## Try a plan

The default onboarding example asks whether conversion can rise from 10% to 11%. With 5,000 eligible users per day, 80% power and a two-sided 5% significance level, the planner recommends **14,751 users per arm**, **29,502 total** and **7 calendar days**. Enrollment takes six days at that traffic level; the seven-day minimum sets the final duration.

Choose an activation, feed, checkout or creator scenario, or edit the inputs directly. Set a decision window to see whether traffic or the observation minimum limits the plan. Move the day slider to explore power at an earlier or later checkpoint. Compare the selected design with 90% power, half the detectable lift and a design without CUPED. Export the assumptions and results as CSV.

## Run locally

```sh
pip install -r requirements.txt
streamlit run app.py
```

## Test

```sh
pip install -r requirements-dev.txt
pytest
```

The tests cover binary and continuous sample sizes, achieved power, CUPED variance reduction, multiple comparisons, decision windows and invalid inputs.

## Repository layout

| Path | Purpose |
| --- | --- |
| `app.py` | Streamlit interface: inputs, results, power curve, scenarios, export |
| `experiment_lab/engine.py` | Statistical engine (standard library only) |
| `tests/test_engine.py` | pytest regression suite |
| [docs/methodology.md](docs/methodology.md) | Formulas, assumptions and limitations |

## Deployment

The web app deploys on Vercel from `web/` (see `vercel.json`). To run the Streamlit version locally, use `streamlit run app.py`.
