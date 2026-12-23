"""Single-campaign ledger. All monetary quantities are integer nanodollars."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

ATTEMPT = 100_000_000
CAMPAIGN = 12_000_000_000


class StopError(Exception):
    """Internal terminal state with a fixed, non-sensitive reason."""


@dataclass(frozen=True)
class Rates:
    """Reviewed upper limits include prompt, schema, history and billable overhead."""

    model: str
    input_nanos: int
    output_nanos: int
    input_limit: int
    output_limit: int

    def cost(self, inputs: int, outputs: int) -> int:
        """Reject invalid usage and missing rates."""
        if any(
            type(n) is not int or n <= 0
            for n in (self.input_nanos, self.output_nanos, self.input_limit, self.output_limit)
        ):
            raise StopError("unpriced")
        if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
            raise StopError("usage_unknown")
        return inputs * self.input_nanos + outputs * self.output_nanos


class Ledger:
    """Serialize reservations. An unresolved request blocks the next dispatch."""

    def __init__(self, path: Path, *, ceiling: int = CAMPAIGN) -> None:
        if type(ceiling) is not int or not 0 < ceiling <= CAMPAIGN:
            raise ValueError("Invalid campaign limit")
        self.ceiling = ceiling
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS usage(
             ticket INTEGER PRIMARY KEY, run TEXT NOT NULL,
             reserved INTEGER NOT NULL, billed INTEGER)""")

    def reserve(self, run: str, amount: int) -> int:
        """Atomically check both caps across processes and restarts."""
        if type(amount) is not int or amount <= 0:
            raise StopError("unpriced")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            unresolved, total, used = db.execute(
                """SELECT count(*)-count(billed),
              coalesce(sum(billed),0),coalesce(sum(CASE WHEN run=? THEN billed END),0)
              FROM usage""",
                (run,),
            ).fetchone()
            if unresolved:
                raise StopError("unresolved")
            if used + amount > ATTEMPT or total + amount > self.ceiling:
                raise StopError("budget")
            row = db.execute("INSERT INTO usage(run,reserved) VALUES(?,?)", (run, amount))
            if row.lastrowid is None:
                raise StopError("accounting")
            return row.lastrowid

    def settle(self, ticket: int, billed: int) -> None:
        """Settle once. Keep any inconsistent reservation open for review."""
        with closing(sqlite3.connect(self.path)) as db, db:
            if (
                type(billed) is not int
                or billed < 0
                or db.execute(
                    "UPDATE usage SET billed=? WHERE ticket=? AND billed IS NULL AND reserved>=?",
                    (billed, ticket, billed),
                ).rowcount
                != 1
            ):
                raise StopError("accounting")

    def totals(self) -> tuple[int, int]:
        """Return billed usage and still-reserved upper bounds separately."""
        with closing(sqlite3.connect(self.path)) as db:
            billed, pending = db.execute("""SELECT coalesce(sum(billed),0),
             coalesce(sum(CASE WHEN billed IS NULL THEN reserved END),0) FROM usage""").fetchone()
            return int(billed), int(pending)
