# EPRA Tariff Simulation Tool — Hackathon 2026

## Yes, This Is a Working Prototype

Run it right now with zero setup:

```bash
python server.py
```

Open `http://localhost:8080` — that's it. No npm, no Docker, no database, no API keys.
The entire stack is a single Python file (`server.py`) serving a self-contained HTML dashboard.
1,000 synthetic Kenyan households are generated, classified, and simulated on startup in under 2 seconds.

---

## The Problem This Solves

Kenya's current residential tariff uses one variable: **how much electricity you consumed**.

That sounds fair. It isn't.

A rural household of 7 people in an informal dwelling using 80 kWh/month pays the same rate as a
Nairobi apartment with 2 high-income earners using 80 kWh/month. Same bill. Completely different
ability to pay. The consumption-only model is blind to that difference — and EPRA currently has no
analytical tool to see it either.

The result:
- Vulnerable households get misclassified and miss subsidies they need
- Subsidies leak to households that don't need them
- Regulators have no simulation environment to test "what if we change the tariff structure?"

---

## What the Tool Does

### Multi-Factor Equity Classification

Instead of consumption alone, every household is scored across four dimensions:

| Factor | Weight | Data Source |
|---|---|---|
| Employment status | 40% of vulnerability | Household profile |
| Presence of elderly / children | 35% of vulnerability | Household profile |
| Income proxy (dwelling + region) | 25% of vulnerability | Geographic proxy |
| Affordability stress (bill % of income) | 40% of equity score | Computed |

This produces an **equity score** that classifies each household as:
- **Highly Vulnerable** — 40% subsidy eligible
- **Vulnerable** — 20% subsidy eligible
- **Non-Vulnerable** — standard rate

### Five Tariff Scenarios Simulated Simultaneously

| Model | Avg Bill (KES) | Gini | Total Subsidy |
|---|---|---|---|
| Consumption-Only (current) | 1,293 | 0.339 | 0 |
| Progressive Tiered | 1,169 | — | 0 |
| Lifeline + Market | 1,096 | — | 256,026 |
| Equity-Adjusted (Multi-Factor) | 1,120 | 0.361 | 48,944 |
| Hybrid Smart (AI-Optimized) | 943 | 0.423 | 33,967 |

The Hybrid Smart tariff achieves a **27% reduction in average bills** while spending **87% less on
subsidies** than the Lifeline model — because it targets subsidies using the equity score rather
than blanket consumption thresholds.

### Interactive Dashboard (6 Screens)

1. **Dashboard** — Population KPIs, consumption distribution, vulnerability breakdown, regional stats
2. **Tariff Comparison** — Side-by-side metrics, Gini charts, subsidy cost comparison
3. **Equity Analysis** — Stacked regional vulnerability chart, how-the-model-works explainer
4. **Household Simulator** — Input any household profile, get instant equity classification and bill
   comparison across all 5 tariff models with a live chart
5. **Households Table** — Browse, filter, and paginate all 1,000 synthetic households
6. **Insights** — Quantified impact of each tariff reform + regulatory recommendations

---

## Why This Wins

### 1. It directly answers the challenge brief

The brief asks for a tool that:
- Analyzes interaction between consumption and socio-economic indicators ✓
- Demonstrates multi-variable classification for vulnerable household identification ✓
- Simulates tariff scenarios to assess affordability and cost recovery impacts ✓
- Provides visualizations for evidence-based regulatory decision making ✓

This prototype does all four, live, in a browser.

### 2. The equity model is novel and defensible

Most tariff reform proposals stop at "add more tiers." This model introduces a **composite equity
score** that separates vulnerability (who you are) from affordability stress (what the bill costs
relative to your income). That distinction matters: a high-consumption household can still be
highly vulnerable. A low-consumption household can be non-vulnerable. Consumption alone cannot
tell you which is which.

### 3. The subsidy efficiency argument is concrete

The tool shows that the Equity-Adjusted model delivers targeted relief at **KES 48,944/month**
versus the Lifeline model's **KES 256,026/month** for a comparable population — a 5× improvement
in subsidy efficiency. That's a number a regulator can take to a budget committee.

### 4. Zero-friction demo

Judges at a hackathon see dozens of slide decks and half-broken prototypes. This one runs
immediately on any machine with Python 3.6+. No installation. No internet required after the
Chart.js CDN loads once. The demo is the pitch.

### 5. Real-world upgrade path is clear

The synthetic data layer is a clean swap. Replace `SyntheticDataGenerator` with a CSV reader or
a database query and the entire model runs on real KPLC billing data. The equity model weights
are configurable constants — EPRA can recalibrate them with survey data without touching the
simulation logic.

---

## Equity Model Algorithm (Auditable)

```
vulnerability_score =
    (0.40 if Unemployed else 0.20 if Self-employed else 0.00)
  + (0.20 if has_elderly)
  + (0.15 if has_children)
  + (0.25 if income_proxy < 0.4)
  → capped at 1.0

income_proxy =
    dwelling_score × 0.6 + region_development_index × 0.4
    (Informal=0.2, House=0.6, Apartment=0.7)
    (Rural=0.2, Kisumu=0.4, Nakuru=0.5, Mombasa=0.6, Nairobi=0.8)

affordability_stress =
    (monthly_bill / estimated_income) / 0.05
    → capped at 1.0

equity_score = vulnerability_score × 0.6 + affordability_stress × 0.4

≥ 0.6  →  Highly Vulnerable (40% subsidy)
≥ 0.5  →  Vulnerable (20% subsidy)
< 0.5  →  Non-Vulnerable
```

Every weight is visible, adjustable, and explainable to a non-technical regulator.

---

## Running the Tool

```bash
# Web dashboard (recommended)
python server.py
# → http://localhost:8080

# CLI demo (no browser needed)
python run_demo.py
```

Python 3.6+ standard library only. No pip install required for the server.
Flask is only needed if you run the optional `backend/app.py` API separately.

---

## What a Real Deployment Looks Like

| Phase | Action | Timeline |
|---|---|---|
| Pilot | Replace synthetic data with KPLC sample billing data (anonymised) | Month 1 |
| Calibration | Run equity model against KNBS household survey to validate income proxies | Month 2–3 |
| Integration | Connect to EPRA's existing data systems via REST API | Month 3–4 |
| Production | Host on EPRA infrastructure, add user auth, export to PDF/Excel | Month 5–6 |

The core model does not change between prototype and production. That's the point.

---

*Built for EPRA Hackathon 2026 — Challenge 1: Optimal Tariff Design for Energy Affordability & Equity*
