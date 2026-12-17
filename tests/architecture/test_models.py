"""Enforce C1-C8 on a freshly parsed manifest without warehouse access."""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

type Node = dict[str, Any]
KNOWN: dict[tuple[str, str], str] = {}
LAYERS = {"bronze": r"brz_olist__\w+", "silver": r"slv_\w+", "gold": r"(dim|fct)_\w+"}
FK = {
    "customer_id": "dim_customer",
    "seller_id": "dim_seller",
    "product_id": "dim_product",
    "purchase_day": "dim_date",
    "customer_state": "dim_geography",
    "order_id": "fct_orders",
}


@pytest.fixture(scope="module")
def manifest(tmp_path_factory: pytest.TempPathFactory) -> Node:
    target = tmp_path_factory.mktemp("parsed")
    dbt = Path(sys.executable).with_name("dbt.exe" if sys.platform == "win32" else "dbt")
    subprocess.run(
        [
            str(dbt),
            "parse",
            "--project-dir",
            "dbt_project",
            "--profiles-dir",
            "dbt_project",
            "--target-path",
            str(target),
        ],
        check=True,
    )
    return dict(json.loads((target / "manifest.json").read_text(encoding="utf8"))["nodes"])


def violations(node: Node, nodes: Node) -> set[str]:
    errors = set()
    name = node["name"]
    layer = node["path"].replace("\\", "/").split("/")[0]
    if layer not in LAYERS or not re.fullmatch(LAYERS[layer], name):
        errors.add("C1")
    parents = node["depends_on"]["nodes"]
    if layer == "bronze":
        if parents != ["source.olist.raw_olist." + name.removeprefix("brz_olist__")]:
            errors.add("C3")
        projection = node["raw_code"].lower().rsplit("select", 1)[-1].split("from")[0]
        if not {"_batch_id", "_source_file", "_loaded_at", "_dlt_load_id"} <= set(
            re.findall(r"\w+", projection)
        ):
            errors.add("C2")
        return errors
    allowed = {"silver": ("brz_", "slv_"), "gold": ("slv_", "fct_", "dim_")}
    if not parents or any(
        not p.startswith("model.") or not p.split(".")[-1].startswith(allowed.get(layer, ()))
        for p in parents
    ):
        errors.add("C3")
    if not node["description"].strip() or not node["patch_path"]:
        errors.add("C4")
    meta = node["config"]["meta"]
    pk = meta.get("primary_key", [])
    tests = [
        t["test_metadata"]
        for t in nodes.values()
        if t.get("attached_node") == node["unique_id"] and t.get("test_metadata")
    ]

    def tested(kind: str, **kwargs: object) -> bool:
        return any(
            t["name"] == kind and all(t["kwargs"].get(k) == v for k, v in kwargs.items())
            for t in tests
        )

    if (
        not meta.get("grain")
        or not pk
        or not all(tested("not_null", column_name=k) for k in pk)
        or not (
            tested("unique_key", keys=pk) or (len(pk) == 1 and tested("unique", column_name=pk[0]))
        )
    ):
        errors.add("C5")
    if not node["config"]["contract"]["enforced"]:
        errors.add("C7")
    for col, info in node["columns"].items():
        if (
            name.startswith("fct_")
            and col in FK
            and FK[col] != name
            and not tested("relationships", column_name=col, field=col, to=f"ref('{FK[col]}')")
        ):
            errors.add("C6")
        if re.search(
            "customer|state|seller_id|order_id|review_id|zip|email|phone|city", col
        ) and not info["meta"].get("pii"):
            errors.add("C8")
    return errors


def findings(nodes: Node) -> set[tuple[str, str]]:
    return {
        (n["name"], rule)
        for n in nodes.values()
        if n["resource_type"] == "model"
        for rule in violations(n, nodes)
    }


def test_architecture(manifest: Node) -> None:
    assert len([n for n in manifest.values() if n["resource_type"] == "model"]) >= 28
    assert not (findings(manifest) - KNOWN.keys())


if KNOWN:

    @pytest.mark.parametrize("finding", list(KNOWN))
    @pytest.mark.xfail(strict=True, reason="Registered architecture debt")
    def test_known(manifest: Node, finding: tuple[str, str]) -> None:
        assert finding not in findings(manifest)


def test_negative_controls(manifest: Node) -> None:
    bronze = manifest["model.olist.brz_olist__orders"]
    assert "C1" in violations(dict(bronze, name="bad"), manifest)
    assert "C3" in violations(
        dict(bronze, depends_on={"nodes": ["source.olist.other.orders"]}), manifest
    )
