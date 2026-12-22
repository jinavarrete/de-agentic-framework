"""Partitioned local assets and an in-process daily schedule."""

from collections.abc import Iterator
from datetime import date
from graphlib import TopologicalSorter
from pathlib import Path

import dagster as dg
from dagster_dbt import build_dbt_asset_specs

from ingestion.sources import FILES
from orchestration.pipeline import PROJECT, Batch, Execution, dbt, execution

manifest = PROJECT / "target/manifest.json"
if not manifest.exists():
    dbt("parse")
days = dg.DailyPartitionsDefinition(start_date="2016-01-01", end_offset=1)
sources = [dg.AssetSpec(["raw_olist", name]) for name in FILES]
models = build_dbt_asset_specs(manifest=manifest)
dependencies = {s.key: {dep.asset_key for dep in s.deps} for s in models}
ordered = [k for k in TopologicalSorter(dependencies).static_order() if k in dependencies]


def assets(
    source: Path,
    target: Path,
    *,
    snapshot: bool = False,
    window_end: date | None = None,
    request: Batch | None = None,
) -> list[dg.AssetsDefinition]:
    """Bind the same graph to separate fixture, daily and full workspaces."""

    def batch(context: dg.AssetExecutionContext) -> Batch:
        day = date.fromisoformat(context.partition_key)
        return request or Batch(
            day, source if snapshot else source / str(day), target, snapshot, window_end
        )

    @dg.multi_asset(specs=sources, partitions_def=days, required_resource_keys={"writer_lock"})
    def raw(context: dg.AssetExecutionContext) -> Iterator[dg.MaterializeResult[None]]:
        context.resources.writer_lock.load(batch(context))
        for spec in sources:
            yield dg.MaterializeResult(asset_key=spec.key)

    @dg.multi_asset(specs=models, partitions_def=days, required_resource_keys={"writer_lock"})
    def warehouse(context: dg.AssetExecutionContext) -> Iterator[dg.MaterializeResult[None]]:
        context.resources.writer_lock.finish()
        for key in ordered:
            yield dg.MaterializeResult(asset_key=key)

    return [raw, warehouse]


def lock_resource(target: Path) -> dg.ResourceDefinition:
    """Keep the lock alive until both in-process asset steps finish."""

    @dg.resource
    def exclusive() -> Iterator[Execution]:
        with execution(target) as job:
            yield job

    return exclusive


def materialize(batch: Batch) -> None:
    """Execute a single partition locally without a daemon."""
    source = batch.source if batch.snapshot else batch.source.parent
    dg.materialize(
        assets(
            source,
            batch.target,
            snapshot=batch.snapshot,
            window_end=batch.window_end,
            request=batch,
        ),
        resources={"writer_lock": lock_resource(batch.target)},
        partition_key=str(batch.day),
        run_config={"loggers": {"console": {"config": {"log_level": "ERROR"}}}},
    )


daily = dg.define_asset_job("daily_olist", executor_def=dg.in_process_executor)
schedule = dg.build_schedule_from_partitioned_job(daily, hour_of_day=6, minute_of_hour=0)
defs = dg.Definitions(
    assets=assets(Path("data/landing"), Path("data/daily")),
    resources={"writer_lock": lock_resource(Path("data/daily"))},
    jobs=[daily],
    schedules=[schedule],
    executor=dg.in_process_executor,
)
