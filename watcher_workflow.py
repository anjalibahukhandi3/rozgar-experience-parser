"""Run one Rozgar job check, with a durable pause for conflicting evidence."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from parse_experience import parse_experience


class Observation(TypedDict):
    source: str
    signal: Literal["open", "closed", "unavailable"]
    evidence: str


class Check(TypedDict, total=False):
    check_id: str
    job_id: str
    sequence: int
    experience: str | None
    observations: list[Observation]
    minimum: float | None
    maximum: float | None
    entry_level: bool | None
    outcome: str
    review_evidence: str
    applied: bool


def extract(state: Check) -> Check:
    minimum, maximum, entry_level = parse_experience(state.get("experience"))
    return {"minimum": minimum, "maximum": maximum, "entry_level": entry_level}


def evaluate(state: Check) -> Check:
    signals = {observation["signal"] for observation in state["observations"]}
    if {"open", "closed"} <= signals:
        return {"outcome": "review"}
    if "open" in signals:
        return {"outcome": "open"}
    if "closed" in signals:
        return {"outcome": "closed"}
    return {"outcome": "retry"}


def review(state: Check) -> Check:
    response = interrupt({"job_id": state["job_id"], "evidence": state["observations"]})
    return {"outcome": response["outcome"], "review_evidence": response["evidence"]}


def build_workflow(checkpointer: SqliteSaver, results: sqlite3.Connection):
    results.execute("""
        CREATE TABLE IF NOT EXISTS checks (
            check_id TEXT PRIMARY KEY, job_id TEXT NOT NULL, sequence INTEGER NOT NULL,
            outcome TEXT NOT NULL, payload TEXT NOT NULL, applied INTEGER NOT NULL
        )
    """)
    results.execute("""
        CREATE TABLE IF NOT EXISTS current_status (
            job_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL, outcome TEXT NOT NULL
        )
    """)

    def save(state: Check) -> Check:
        with results:
            inserted = results.execute(
                "INSERT OR IGNORE INTO checks VALUES (?, ?, ?, ?, ?, 0)",
                (state["check_id"], state["job_id"], state["sequence"],
                 state["outcome"], json.dumps(state)),
            )
            if inserted.rowcount and state["outcome"] in {"open", "closed"}:
                updated = results.execute("""
                    INSERT INTO current_status VALUES (?, ?, ?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        sequence = excluded.sequence, outcome = excluded.outcome
                    WHERE excluded.sequence > current_status.sequence
                """, (state["job_id"], state["sequence"], state["outcome"]))
                results.execute(
                    "UPDATE checks SET applied = ? WHERE check_id = ?",
                    (updated.rowcount, state["check_id"]),
                )
            applied = results.execute(
                "SELECT applied FROM checks WHERE check_id = ?", (state["check_id"],)
            ).fetchone()[0]
        return {"applied": bool(applied)}

    graph = StateGraph(Check)
    graph.add_node("extract", extract)
    graph.add_node("evaluate", evaluate)
    graph.add_node("review", review)
    graph.add_node("save", save)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "evaluate")
    graph.add_conditional_edges(
        "evaluate",
        lambda state: "review" if state["outcome"] == "review" else "save",
        {"review": "review", "save": "save"},
    )
    graph.add_edge("review", "save")
    graph.add_edge("save", END)
    return graph.compile(checkpointer=checkpointer)


def run(database: Path, check_id: str, check: Check | None = None,
        decision: dict[str, str] | None = None) -> dict:
    config = {"configurable": {"thread_id": check_id}}
    with SqliteSaver.from_conn_string(str(database)) as saver:
        with closing(sqlite3.connect(database, check_same_thread=False)) as results:
            graph = build_workflow(saver, results)
            snapshot = graph.get_state(config)
            if check is not None and snapshot.values and any(
                snapshot.values.get(field) != value for field, value in check.items()
            ):
                raise ValueError("This check ID already belongs to a different input")
            if decision is not None:
                if decision.get("outcome") not in {"open", "closed", "retry"}:
                    raise ValueError("Review outcome must be open, closed, or retry")
                if not decision.get("evidence", "").strip():
                    raise ValueError("Review evidence is required")
                if not snapshot.values:
                    raise ValueError("Unknown check ID")
                if snapshot.interrupts:
                    return graph.invoke(Command(resume=decision), config)
            elif not snapshot.values:
                if check is None or check.get("check_id") != check_id:
                    raise ValueError("A matching check input is required")
                return graph.invoke(check, config)

            if snapshot.next and not snapshot.interrupts:
                return graph.invoke(None, config)
            return dict(snapshot.values)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("watcher.sqlite"))
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("check")
    start.add_argument("file", type=Path)
    resume = commands.add_parser("review")
    resume.add_argument("check_id")
    resume.add_argument("outcome", choices=("open", "closed", "retry"))
    resume.add_argument("evidence")
    args = parser.parse_args()

    try:
        if args.command == "check":
            check = json.loads(args.file.read_text(encoding="utf-8"))
            result = run(args.db, check["check_id"], check=check)
        else:
            result = run(args.db, args.check_id, decision={
                "outcome": args.outcome, "evidence": args.evidence,
            })
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
