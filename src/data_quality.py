"""X4: a self-contained data-quality report for the P06 input files."""

from __future__ import annotations

import base64
import html
import io
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from src.config import DATA_DIR, OUTPUT_DIR, get_scope
from src.validate import validate_claims


def _clean_text(series: pd.Series) -> pd.Series:
    values = series.astype("string").fillna("").str.strip()
    return values[values != ""]


def _infer_column(series: pd.Series) -> dict:
    non_empty = _clean_text(series)
    empty = int(len(series) - len(non_empty))
    distinct = int(non_empty.nunique())

    numeric = pd.to_numeric(non_empty, errors="coerce")
    if len(non_empty) and numeric.notna().all():
        return {
            "type": "numeric",
            "empty": empty,
            "distinct": distinct,
            "summary": f"min={numeric.min():g}, max={numeric.max():g}",
            "values": numeric,
        }

    dates = pd.to_datetime(non_empty, format="%Y-%m-%d", errors="coerce")
    if len(non_empty) and dates.notna().all():
        return {
            "type": "date",
            "empty": empty,
            "distinct": distinct,
            "summary": f"min={dates.min().date()}, max={dates.max().date()}",
            "values": dates,
        }

    top = non_empty.value_counts().head(5)
    summary = "; ".join(f"{value} ({count})" for value, count in top.items())
    return {
        "type": "text",
        "empty": empty,
        "distinct": distinct,
        "summary": summary or "-",
        "values": non_empty,
    }


def _png_data_uri(fig) -> str:
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight", dpi=110)
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def _chart_for_column(series: pd.Series, kind: str, title: str) -> str | None:
    values = series.dropna()
    if values.empty:
        return None
    fig, axis = plt.subplots(figsize=(7, 2.8))
    if kind == "numeric":
        axis.hist(values.astype(float), bins=min(12, max(3, values.nunique())))
        axis.set_xlabel(title)
        axis.set_ylabel("Count")
    else:
        axis.hist(values, bins=min(12, max(3, values.nunique())))
        axis.set_xlabel(title)
        axis.set_ylabel("Count")
        fig.autofmt_xdate()
    axis.set_title(title)
    fig.tight_layout()
    return _png_data_uri(fig)


def _rejected_chart(rejected: list) -> str | None:
    if not rejected:
        return None
    counts = Counter(row.reason_code for row in rejected)
    fig, axis = plt.subplots(figsize=(7, 2.8))
    axis.bar(list(counts.keys()), list(counts.values()), color="#3b6ea8")
    axis.set_ylabel("Rows")
    axis.set_title("Rejected rows by reason code")
    fig.tight_layout()
    return _png_data_uri(fig)


def _observations(claims: pd.DataFrame, rejected: list) -> list[str]:
    observations: list[str] = []
    total = len(claims)
    rejected_count = len(rejected)
    observations.append(
        f"The records file contains {total} rows; {rejected_count} "
        f"({rejected_count / total:.1%}) are rejected before the review pipeline."
    )
    if rejected:
        top_reason, top_count = Counter(row.reason_code for row in rejected).most_common(1)[0]
        observations.append(
            f"The most frequent rejection reason is {top_reason} ({top_count} rows)."
        )
    if "CategoryCode" in claims and not claims["CategoryCode"].dropna().empty:
        top_categories = claims["CategoryCode"].value_counts()
        top_category = top_categories.index[0]
        top_category_count = int(top_categories.iloc[0])
        observations.append(
            f"The most frequent claim category is {top_category} "
            f"({top_category_count} claims); this is where reviewers will spend most time."
        )
    if "Amount" in claims:
        amounts = pd.to_numeric(claims["Amount"], errors="coerce").dropna()
        if not amounts.empty:
            observations.append(
                f"Claim amounts range from {amounts.min():g} to {amounts.max():g} "
                "in the original currencies."
            )
    return observations[:3]


def write_data_quality_report(
    *,
    scope: str = "team",
    data_dir: Path = DATA_DIR,
    output_dir: Path = OUTPUT_DIR,
) -> Path:
    config = get_scope(scope)
    claims_path = data_dir / config.records_file
    claims = pd.read_csv(claims_path, dtype=str, keep_default_na=False)
    participants = pd.read_csv(data_dir / "participants.csv", dtype=str, keep_default_na=False)
    categories = pd.read_csv(data_dir / "categories.csv", dtype=str, keep_default_na=False)

    validation = validate_claims(
        claims_path,
        data_dir / "participants.csv",
        data_dir / "categories.csv",
    )

    tables: list[dict] = []
    charts: list[tuple[str, str]] = []
    for file_name, frame in (
        (config.records_file, claims),
        ("participants.csv", participants),
        ("categories.csv", categories),
    ):
        for column in frame.columns:
            info = _infer_column(frame[column])
            tables.append(
                {
                    "file": file_name,
                    "column": column,
                    "type": info["type"],
                    "empty": info["empty"],
                    "distinct": info["distinct"],
                    "summary": info["summary"],
                }
            )
            if info["type"] in {"numeric", "date"}:
                chart = _chart_for_column(info["values"], info["type"], f"{file_name}: {column}")
                if chart:
                    charts.append((f"{file_name}: {column}", chart))

    rejected_chart = _rejected_chart(validation.rejected)
    observations = _observations(claims, validation.rejected)

    rows_html = "\n".join(
        "<tr>"
        f"<td>{html.escape(row['file'])}</td>"
        f"<td>{html.escape(row['column'])}</td>"
        f"<td>{row['type']}</td>"
        f"<td>{row['empty']}</td>"
        f"<td>{row['distinct']}</td>"
        f"<td>{html.escape(row['summary'])}</td>"
        "</tr>"
        for row in tables
    )
    charts_html = "\n".join(
        f"<h3>{html.escape(title)}</h3><img src='{uri}' alt='{html.escape(title)}' />"
        for title, uri in charts
    )
    rejected_html = (
        f"<h2>Rejected rows by reason code</h2><img src='{rejected_chart}' "
        "alt='Rejected rows by reason code' />"
        if rejected_chart
        else "<h2>Rejected rows by reason code</h2><p>No rejected rows.</p>"
    )
    observations_html = "".join(f"<li>{html.escape(text)}</li>" for text in observations)

    document = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>P06 GrantCheck data-quality report</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 1100px; color: #20242a; }}
h1, h2, h3 {{ color: #173b63; }}
table {{ border-collapse: collapse; width: 100%; margin: 1rem 0 2rem; }}
th, td {{
    border: 1px solid #d5dbe3;
    padding: 0.4rem 0.55rem;
    text-align: left;
    vertical-align: top;
}}
th {{ background: #eef3f8; }}
img {{ max-width: 100%; border: 1px solid #d5dbe3; margin-bottom: 1rem; }}
code {{ background: #f2f4f7; padding: 0.1rem 0.25rem; }}
</style>
</head>
<body>
<h1>P06 GrantCheck — data-quality report</h1>
<p>Generated from <code>{html.escape(str(claims_path))}</code> plus the master files.
Scope: <strong>{html.escape(config.name)}</strong>.</p>
<h2>Observations</h2>
<ol>{observations_html}</ol>
<h2>Column profile</h2>
<table>
<thead><tr><th>File</th><th>Column</th><th>Type</th><th>Empty</th><th>Distinct</th><th>Summary</th></tr></thead>
<tbody>{rows_html}</tbody>
</table>
<h2>Charts</h2>
{charts_html}
{rejected_html}
<p>Generated by the project's own <code>src/data_quality.py</code>;
no external profiling service.</p>
</body>
</html>
"""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "data_quality.html"
    path.write_text(document, encoding="utf-8")
    return path
