# Data attribution

[Olist, Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
is distributed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
The Apache license in this repository covers code. Keep Olist files outside Git. Credit
Olist, link the source and license, indicate changes, restrict use to noncommercial purposes
and apply the same license when sharing adaptations. Use invented records in public demos.

## Local snapshot

Set KAGGLE_API_TOKEN or the legacy pair KAGGLE_USERNAME and KAGGLE_KEY in the environment.
Run `make data`, then `make snapshot`, `make warehouse` and `make reconcile` from the repository root.
For a deliberately anonymous request use `uv run python -m ingestion.download --public`
instead of `make data`. This mode never sends credentials and depends on public access.
Direct HTTPS keeps the downloader dependency-free and allows checking the license before
requesting the archive. A pre-existing data/raw directory is never overwritten.
The loader writes data/warehouse.duckdb and keeps pipeline state in data/dlt.
Use the snapshot command only in a workspace reserved for full snapshots.
