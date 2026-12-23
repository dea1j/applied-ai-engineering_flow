# Week 4 — Evaluation Protocol & Methodology

- **Notebook:** [`notebooks/Week_04_Eval_Protocol_ReAct_Calculator.ipynb`](../notebooks/Week_04_Eval_Protocol_ReAct_Calculator.ipynb)
- **Anchor Reading:** *AI Agents That Matter* (Kapoor et al., 2025)

---

## Motivation & Pre-Registered Claim
Motivated by the silent intermediate hallucination caught in Week 3 (`1,673.75` right final total, wrong Month 2 step `1,361.496` vs. `1,360.776`), this protocol specifies a controlled evaluation of the minimal ReAct calculator agent against simple no-tool baselines.

- **Testable Hypothesis:** On a frozen 15-problem hold-out set, the Week 3 ReAct agent will reach **>= 90% final-answer accuracy** and **>= 85% intermediate-step faithfulness**, beating a 3-attempt warming baseline by **>= 20 percentage points** while staying within **<= 2.5x** of the zero-shot baseline's average total tokens per problem.

---

## Experimental Design

All systems use the same model (`openai/gpt-oss-20b`, `reasoning_effort="low"`), hold-out split, and numeric parser:

| System | Role | Configuration |
| :--- | :--- | :--- |
| **Baseline A: Zero-Shot Direct** | Lower-bound control | Single call, `temperature=0.0`, no tools |
| **Baseline B: Warming Retry (3x)** | Strong simple baseline (Kapoor et al.) | 3 no-tool calls at `temperature=[0.0, 0.5, 1.0]`, majority vote (tie-break: `0.0`) |
| **Treatment: Week 3 ReAct Agent** | System under test | Native tool calling (`max_steps=6`), `temperature=0.0`, AST `calculate()` |

### Stratified Hold-Out Split (15 Fresh Cases, Locked Before Running)
- **Stratum 1 — Standard Multi-Step (5 cases):** Cloud VM discounts, truck capacity, SaaS seat billing, percentage splits, bakery net profit.
- **Stratum 2 — Precision-Heavy & Compound (5 cases):** Multi-quarter growth, annual compounding, sequential filtering, battery degradation, stacked tax + processing fees.
- **Stratum 3 — Edge & Adversarial (5 cases):** Division by zero (`UNDEFINED`), distractor numbers, unit conversion, zero-quantity boundary, negative balance.

---

## Metrics, Controls & Failure Taxonomy

- **Metrics:**
  1. Final-answer accuracy (`±0.01`, or explicit undefined for division by zero).
  2. Intermediate-step faithfulness (manual audit of every arithmetic step shown in prose).
  3. Total token cost (all loop turns, system prompts, schemas, and tool observations) + wall-clock latency.
- **Confounds Controlled:** Strip currency/commas before grading (avoiding Week 2 format traps), run Baseline B across 3 seeds, freeze prompts before touching the hold-out split.
- **Root-Cause Failure Tags:** `MENTAL_MATH_BYPASS`, `INTERMEDIATE_DRIFT`, `TOOL_ARG_ERROR`, `FORMULA_MISREAD`, `LOOP_TIMEOUT`.

---

## Engineering Takeaway
Always separate `dev` and `test` splits, compare agent loops against strong simple baselines (like warming retry), count every loop token honestly, and log structured failure categories rather than just a single headline accuracy number.
