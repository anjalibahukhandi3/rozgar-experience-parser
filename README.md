# Rozgar Job Watcher

`parse_experience(text)` takes an isolated experience requirement and returns
`(min_years, max_years, is_entry_level)`. It converts months to years. A role
qualifies when someone with at most two years meets its stated experience
requirement. A missing or ambiguous requirement returns `(None, None, None)`.
An uncapped requirement has `None` as its maximum.

Use Python 3.10 or later. From this folder, run:

```sh
python -m pip install pytest
python -m pytest -q test_parse_experience.py
```

The eight pytest cases match the examples in Q4 of the design.

See [WORKFLOW.md](WORKFLOW.md) for the optional LangGraph demo and full test suite.

## AI tools used

I used OpenAI Codex for drafting and testing, and Claude for planning, prompt
writing and draft review. Codex also checked official sources. I checked the
numbers, reviewed the draft and provided edits. The watcher's proposed LLM
was never run.
