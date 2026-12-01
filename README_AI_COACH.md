## AI Coach (extension)

After the course, the tracker was extended with an **AI habit coach** (menu option `[7]`).
It summarises all habits (streaks, missed periods, status) and asks a large language model
for up to three practical tips. This extension was developed with Claude as an AI coding assistant;
all generated code was reviewed and is covered by tests.

### How it works
- `ai_coach.build_summary()` turns the habit data into a short, deterministic text (pure function).
- `ai_coach.ask_coach()` sends this text to the Anthropic API and returns the advice.
- Without an API key, or if the API is unreachable, the app shows a clear message instead of crashing.

### Setup
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-key"      # Windows: set ANTHROPIC_API_KEY=your-key
python main.py                            # choose [7] Ask the AI coach
```
Never commit your API key to Git.

### Tests
`test_ai_coach.py` uses a fake client, so no API calls and no costs:
```bash
pytest -v
```

### Bug found while building the extension
The missed-period count included days **before a habit was created**, so new habits looked
"struggled". `Habit.count_breaks()` now starts counting at the creation date (covered by a test).

### Limits observed
- The model can phrase numbers loosely; the prompt tells it to use only the given data.
- Answers vary between runs, so the tests check the request and error handling, not the wording.

### Limits observed (3 runs on the same data)
- Formatting rules are ignored: all answers used Markdown bold (`**...**`) despite "plain text" in the prompt.
- Instructions are followed inconsistently: "praise one habit" was respected in 1 of 3 runs.
- Answers vary: the third run picked a different habit to improve, so tests check the request
  and error handling, not the wording.
- One run stated that every habit is currently broken. I verified this against the app's own
  analysis (option 5): it was correct, as the test data has no completions in the last 30 days.
- With a 400-token limit the model sometimes spent all tokens on thinking and returned no text.
  I found this via `stop_reason` and content blocks, raised the limit and added a test.