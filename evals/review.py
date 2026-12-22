"""Build a local, static review page from sanitized packets only."""

import argparse
import json
from html import escape
from pathlib import Path

from evals.reservation import Reservation, reserve


def render(reservation: Reservation) -> str:
    """Render opaque case references and packet facts in a shuffled, label-free view."""
    blocks = []
    for index, row in enumerate(reservation.review(), 1):
        packet = row["packet"]
        checks = escape(" / ".join(packet["checks"]) or "No failed checks")
        signals = escape(
            ", ".join(s.replace("_", " ") for s in packet["signals"]) or "None visible"
        )
        states = "".join(
            f"<tr><th>{escape(g['state'])}</th><td>{g['orders']}</td><td>{g['delivered']}</td>"
            f"<td>{g['reviews']}</td>"
            f"<td>{g['extra_cents'] if g['extra_cents'] is not None else 'N/A'}</td></tr>"
            for g in packet["groups"]
        )
        table = (
            "<table><tr><th>State</th><th>Orders</th><th>Delivered with dates</th>"
            "<th>Reviews</th><th>Repeated value (cents)</th></tr>" + states + "</table>"
            if states
            else "<p>No state breakdown available.</p>"
        )
        case_id = escape(row["id"])
        detail = escape(json.dumps(packet, indent=2, default=str))
        blocks.append(f"""
        <article id="c{index}">
        <header><small>{index:02} / {len(reservation.cases)}</small> <code>{case_id}</code></header>
        <h2>{checks}</h2>
        <p>Eligible orders <b>{packet["orders"]}</b> &nbsp; First count
        <b>{packet["affected_count"] or "N/A"}</b></p>
        <p>Observed patterns &middot; {signals}</p>
        <details><summary>State aggregates</summary>{table}</details>
        <details><summary>Full visible packet</summary><pre>{detail}</pre></details>
        </article>""")
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Olist | Blind evidence review</title><style>
    body{background:#f4f7fa;color:#153248;font:16px/1.5 system-ui;margin:3% auto;
    width:min(94%,960px)}article{background:white;padding:1.3em;margin:1em 0;
    border:1px solid #cbd9e3;border-radius:12px;break-inside:avoid}
    small,summary{color:#006957;font-weight:650}summary{cursor:pointer}
    header{display:flex;justify-content:space-between;flex-wrap:wrap}
    code{font-size:13px} h2{font-size:19px;overflow-wrap:anywhere}
    table{width:100%;font-size:14px;text-align:right}td,th{border-bottom:1px solid #ddd}
    pre{overflow:auto}details{margin:0.5em 0;overflow:auto}</style>
    <main><small>V0.3 &nbsp; / &nbsp; PRIVATE REVIEW</small>
    <h1>Can this packet support a diagnosis?</h1>
    <p>Use only the visible evidence. For each case decide whether no intervention is needed,
    each fault has independent support, or the evidence is insufficient.
    When unsure, identify two plausible causes and the missing check that would
    distinguish them. Flag any misleading clue, unsupported second cause or visible label.</p>
    <p>Record exceptions by case number. Approve only after reviewing the complete set.
    No automated decision is shown. Keep this file private.</p>"""
        + "".join(blocks)
        + "</main></html>"
    )


def main() -> None:
    """Write a fresh local review directory. Never set a human approval flag."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = reserve(args.root, args.source)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "index.html").write_text(render(result), encoding="utf8")
    (args.output / "receipt.json").write_text(
        json.dumps(result.report, indent=2) + "\n", encoding="utf8"
    )
    print(json.dumps(result.report))


if __name__ == "__main__":
    main()
