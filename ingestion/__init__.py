"""Ingestion and execution targets for the lakehouse.

Moves landing files into Bronze and runs the dbt project on the ``local`` (DuckDB) target;
the ``databricks`` target is added in v0.5.
"""
