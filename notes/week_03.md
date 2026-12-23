# Week 3 — Minimal ReAct Agent Loop & Safe Tool Use

- **Notebook:** [`notebooks/Week_03_Minimal_ReAct_Agent_Loop.ipynb`](../notebooks/Week_03_Minimal_ReAct_Agent_Loop.ipynb)
- **Setup:** Groq Cloud API (`openai/gpt-oss-20b`, `temperature=0.0`, `reasoning_effort="low"`, `max_steps=6`) with a single AST-sandboxed `calculate()` tool (never `eval()`).

---

## Key Findings

### 1. Text-Based ReAct vs. Native Tool Calling
- **Failure 1 (`400 output_parse_failed`):** Running a classic 2022 text-based ReAct loop with `stop=["Observation:"]` crashed Groq's server-side parser because the stop sequence truncated the reasoning model's thinking block before it closed.
- **Failure 2 (`400 tool_use_failed`):** Removing `stop` and prompting for plain-text `Action: calculate(...)` still failed (`Tool choice is none, but model called a tool`) because tool-tuned models attempt native JSON tool calls as soon as a tool is described.
- **Fix:** Registering `calculate` via native function calling (`tools=TOOLS`, `tool_choice="auto"`) and branching the loop on `msg.tool_calls` solved both errors cleanly.

### 2. Test Results & Silent Failure Mode
- **Test 1 (Multi-step server cost):** Split cleanly into 2 tool calls (`47.85 * 13 * 9` -> `5598.45`, then `5598.45 * 0.875` -> `4898.64375`) and returned `$4,898.64` in 3 steps.
- **Test 2 (Compound percentage — silent intermediate math hallucination):** Passed the full compound formula (`1240*1.18*0.93*1.23` -> `1673.75448`) in a single tool call and got the exact final total (`1,673.75`). However, while writing out the step-by-step prose explanation without calling the tool for intermediate steps, it hallucinated Month 2 as `1,463.2 * 0.93 = 1,361.496` instead of the true value `1,360.776`.
- **Test 3 (Division by zero):** Called `calculate('500 / 0')`, received `ERROR: division by zero` as a tool observation, and recovered gracefully in Step 2 instead of crashing or looping until `max_steps`.

---

## Engineering Takeaway
- Match the agent loop to the model's native tool-calling protocol rather than forcing text-based `stop` sequences onto reasoning models.
- Always sandbox evaluators with AST (never `eval()`) and return exceptions as structured tool observations so the loop can recover.
- Never assume a correct final answer means the intermediate reasoning is faithful—grounding only covers the exact expressions sent to the tool.
