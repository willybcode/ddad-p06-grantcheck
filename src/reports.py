"""Run the SQL report file and export each result as output/sql/Qn.csv."""

from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path

_MARKER_RE = re.compile(r"^--\s*(Q\d+|PRECISION)\s*$", re.IGNORECASE)


def load_queries(path: Path) -> dict[str, str]:
    queries: dict[str, str] = {}
    current: str | None = None
    lines: list[str] = []

    def flush() -> None:
        nonlocal current, lines
        if current is not None:
            sql = "\n".join(lines).strip()
            if sql:
                queries[current.upper()] = sql
        current, lines = None, []

    for line in Path(path).read_text(encoding="utf-8").splitlines():
        match = _MARKER_RE.match(line.strip())
        if match:
            flush()
            current = match.group(1).upper()
        elif current is not None:
            lines.append(line)
    flush()
    return queries


def run_query(connection: sqlite3.Connection, sql: str) -> tuple[list[str], list[sqlite3.Row]]:
    cursor = connection.execute(sql)
    columns = [description[0] for description in cursor.description or []]
    return columns, cursor.fetchall()


def export_query_csv(
    connection: sqlite3.Connection,
    sql: str,
    path: Path,
) -> int:
    columns, rows = run_query(connection, sql)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[column] for column in columns])
    return len(rows)


def export_reports(
    connection: sqlite3.Connection,
    queries_path: Path,
    output_dir: Path,
    *,
    query_ids: tuple[str, ...] = ("Q1", "Q2", "Q3", "Q4", "Q5"),
) -> dict[str, int]:
    queries = load_queries(queries_path)
    counts: dict[str, int] = {}
    for query_id in query_ids:
        if query_id not in queries:
            raise KeyError(f"Query {query_id} is missing from {queries_path}")
        counts[query_id] = export_query_csv(
            connection,
            queries[query_id],
            output_dir / f"{query_id}.csv",
        )
    return counts
