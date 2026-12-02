"""Production-like world: replays Olist day by day into the landing zone.

Injects labelled chaos scenarios (schema drift, null spikes, duplicates, ...) and writes a
``chaos_manifest.json`` with the ground truth that the evals score agents against.
"""
