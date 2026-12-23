# One-Time Repo Reorganization Plan

Execute these steps carefully while preserving all existing notebooks, notes, and git history:

1. **Audit existing files first:** List everything currently in the repo and map existing notebooks or Markdown docs to the target folders defined in `GEMINI.md` (`notebooks/`, `src/`, `tests/`, `results/`, `notes/`). Do not delete any existing user work.
2. **Create missing folders & config:**
   - Create `notebooks/`, `src/`, `tests/`, `results/week_05/`, `results/week_06/`, and `notes/`.
   - Add or update `.gitignore` to ignore `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, and `.ipynb_checkpoints/`.
   - Create `.antigravityignore` ignoring `.venv/`, `__pycache__/`, `.git/`, and large raw datasets so agent context stays lean.
   - Create `requirements.txt` with `openai`, `groq`, `jsonschema`, `pytest`, and `matplotlib`.
3. **Move existing files cleanly:** Use `git mv` where possible to move existing `.ipynb` files into `notebooks/` and existing memos/drafts into `notes/`.
4. **Generate starter `src/` modules:**
   - `src/llm_client.py`: Swappable OpenAI-compatible client supporting `provider="groq"` (using `GROQ_API_KEY`) and `provider="ollama"` (`http://localhost:11434/v1`).
   - `src/group_chat_tools.py`: Contains the 6 Week 5/6 mini group chats, `DECISION_SCHEMA`, whitespace normalizer, `get_chat_thread`, `verify_quote`, and explicit `NOT_FOUND` vs `NO_DECISION` handling.
5. **Generate model-free tests:**
   - `tests/test_week6_tools.py`: Tests valid quotes, paraphrased/invalid quotes, Unicode `\u202f` space normalization, missing `T99` returning a structured `NOT_FOUND` error (not `NO_DECISION`), and JSON schema validation — with zero live API calls.
6. **Generate documentation:**
   - Update root `README.md` with a clean Weeks 1–6 progress table summarizing the headline findings from `GEMINI.md`.
   - Create `notes/phase_1_log.md` summarizing Weeks 1–4.
7. **Verify:** Run the unit test suite (`pytest` or `python -m unittest`) and confirm all tests pass. Show a final summary of moved/created files.
