# Run the LangGraph worker prototype

Install Python 3.11 or later. In this directory, run:

```sh
python -m pip install -r requirements-workflow.txt
python -m pytest -q
python watcher_workflow.py --db demo.sqlite check example-conflict.json
python watcher_workflow.py --db demo.sqlite review check-1 open "Reviewer verified the application still accepts submissions."
```

The first command that runs the workflow reads saved observations and uses the
existing experience parser. It finds two conflicting signals and prints an
interrupt with the evidence. The second command resumes from the same database
and check ID. Look for `"outcome": "open"` and `"applied": true`. Repeating
the review returns the saved decision. A newer check takes precedence over an
older review.

The fixture represents observations that a live fetcher would produce. Supply
a unique check ID per check and an increasing sequence per job. An unavailable
source produces a stored `retry` outcome and leaves the job status alone.

This local prototype uses SQLite for checkpoints and results. It runs one CLI
command at a time. For deployment, connect the fetcher and scheduler, have the
queue consume retry and resume work, and use PostgreSQL for shared storage.
The full watcher also needs its closure-proof and 12-hour freshness rules
before any automated changes to live listings.
