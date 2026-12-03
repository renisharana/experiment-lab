# Experiment Lab

Estimate how many users an A/B test needs and how long enrollment will take. Product managers and growth analysts can compare designs before committing traffic to an experiment.

## Try a plan

The default onboarding example asks whether conversion can rise from 10% to 11%. With 5,000 eligible users per day, 80% power and a two-sided 5% significance level, the planner recommends **14,751 users per arm**, **29,502 total** and **7 calendar days**. Enrollment takes six days at that traffic level. The seven-day minimum sets the final duration.

Choose an illustrative activation, feed, checkout or creator scenario, or edit the inputs directly. Results update as you type. Set a decision window to see whether traffic or the observation minimum limits the plan. Move the runtime slider to explore power at an earlier or later checkpoint. Compare the selected design with 90% power, half the detectable lift and a design without CUPED. Export the assumptions and results as CSV or print the plan to PDF.

## Run locally

From the repository root, run:

```sh
python3 -m http.server 8000 --directory public
```

Open http://localhost:8000. The planner runs entirely in the browser. It requires no installation, API keys, database or analytics service.

## Test

```sh
node --test tests/engine.test.js
```

The regression suite covers binary and continuous sample sizes, achieved power, variance reduction, multiple comparisons, observation windows and invalid inputs.

## Repository layout

| Path | Purpose |
| --- | --- |
| `public/index.html` | Planner inputs, results and accessible labels |
| `public/assets/` | Statistical engine, interface logic and styles |
| `tests/engine.test.js` | Dependency-free Node.js regression checks |
| [docs/methodology.md](docs/methodology.md) | Formulas, assumptions and limitations |

## Deployment

Vercel serves the contents of `public/` as static files. Use the **Other** framework preset and the repository root. The output directory is configured in `vercel.json`. No install or build command is required.
