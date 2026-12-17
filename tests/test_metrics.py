"""Hand-calculated controls for joins, date boundaries and null denominators."""

import re
from pathlib import Path

import duckdb


def sql(path: str) -> str:
    # These SQL files use only simple dbt refs. Bind them to local in-memory tables.
    text = (Path("dbt_project") / path).read_text(encoding="utf8")
    return re.sub(r"{{ ref\('([a-z_]+)'\) }}", r"\1", text)


def test_metrics() -> None:
    with duckdb.connect() as db:
        db.execute("""
            create table fct_orders as select * from (values
                ('a','c','delivered','2026-01-01','2026-01-04','2026-01-03'),
                ('b','c','canceled','2026-01-01',null,null),
                ('d','c','unavailable','2026-01-01',null,null),
                ('e','c','delivered','2026-01-02',null,null),
                ('f','c','delivered','2026-01-03',null,null)
            ) t(order_id,customer_id,order_status,purchase_day,
                order_delivered_customer_date,order_estimated_delivery_date);
            create table dim_customer as select 'c' customer_id, 'SP' customer_state;
            create table fct_order_items as select * from (values
                ('a',10),('a',20),('b',90),('d',40),('e',25)) t(order_id,price);
            create table fct_reviews as select * from (values
                ('a',3),('a',5),('b',1)) t(order_id,review_score);
        """)
        db.execute(
            "create table fct_daily_state_kpis as " + sql("models/gold/fct_daily_state_kpis.sql")
        )
        assert db.execute("select count(*) from fct_daily_state_kpis").fetchone() == (2,)
        metrics = sql("analyses/metrics.sql")
        assert db.execute(metrics + " where purchase_day='2026-01-01'").fetchone() == (
            30,
            30,
            100,
            4,
        )
        assert db.execute(metrics + " where purchase_day='2026-01-02'").fetchone() == (
            25,
            25,
            None,
            None,
        )
        assert db.execute(metrics).fetchone() == (55, 27.5, 100, 4)
