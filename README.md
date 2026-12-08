# Rozgar Job Watcher

`parse_experience(text)` takes an isolated experience requirement and returns
`(min_years, max_years, is_entry_level)`. It converts months to years. A role
qualifies when someone with at most two years meets its stated experience
requirement. A missing or ambiguous requirement returns `(None, None, None)`.
An uncapped requirement has `None` as its maximum.

Use Python 3.10 or later. From this folder, run:

```sh
python -m pip install pytest
python -m pytest -q
```

The eight pytest cases match the examples in Q4 of the design.

## AI tools used

 OpenAI Codex for drafting, and Claude for planning and draft review. 
