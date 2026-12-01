"""
Feature catalogue and CVI drop-in discovery.

CVI drop-in contract
--------------------
Place outputs in ``data/cvi_outputs/<name>.parquet`` with columns:

* ``east_ll``, ``north_ll`` — int, canonical 100 m SW-corner keys (EPSG:3035)
* one or more score columns

Numeric columns are treated as continuous. Integer or string columns with
≤50 distinct values are treated as categorical (e.g. cluster / latent IDs).

Optional ``<name>.meta.json``::

    {
      "label": "My CVI v1",
      "description": "...",
      "model": "topk_sae",
      "matrix_version": "v1",
      "created_at": "2026-10-20",
      "higher_is_worse": true,
      "columns": {
        "cvi_score": {"label": "CVI", "unit": "z", "kind": "continuous"}
      }
    }

The app rescans the folder on each run; no cache rebuild is required.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lib.paths import AGG_KREIS, CELLS_100M, CVI_OUTPUTS, FEATURES_JSON, SOURCES_JSON
from lib.provenance import provenance_caption


@dataclass
class Feature:
    column: str
    block: str = ""
    component: str = ""
    indicator: str = ""
    unit: str = ""
    source: str = ""
    note: str = ""
    n_obs: int = 0
    n_cells: int = 0
    observed_frac: float = 0.0
    mean: float | None = None
    min: float | None = None
    max: float | None = None
    # Provenance
    source_id: str = ""
    provider: str = ""
    product: str = ""
    year: str = ""
    native_resolution: str = ""
    grid_resolution: str = "100 m"
    crs: str = "EPSG:3035"
    license: str = ""
    resampling: str = ""
    inventory_id: str = ""
    url: str = ""

    @property
    def label(self) -> str:
        ind = self.indicator or self.column
        unit = f" ({self.unit})" if self.unit else ""
        return f"{ind}: {self.column}{unit}"

    @property
    def provenance_line(self) -> str:
        return provenance_caption({
            "provider": self.provider,
            "product": self.product,
            "year": self.year,
            "native_resolution": self.native_resolution,
            "grid_resolution": self.grid_resolution,
            "license": self.license,
        })

    def provenance_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "provider": self.provider,
            "product": self.product,
            "year": self.year,
            "native_resolution": self.native_resolution,
            "grid_resolution": self.grid_resolution,
            "crs": self.crs,
            "license": self.license,
            "resampling": self.resampling,
            "inventory_id": self.inventory_id,
            "url": self.url,
        }


@dataclass
class DataSource:
    id: str
    title: str = ""
    provider: str = ""
    inventory_id: str = ""
    year: str = ""
    native_resolution: str = ""
    grid_resolution: str = "100 m"
    crs: str = "EPSG:3035"
    license: str = ""
    resampling: str = ""
    coverage: str = ""
    description: str = ""
    url: str = ""
    product: str = ""
    feature_count: int = 0
    columns: list[str] = field(default_factory=list)


@dataclass
class CVIColumn:
    name: str
    label: str = ""
    unit: str = ""
    kind: str = "continuous"  # continuous | categorical
    cache_column: str = ""

    @property
    def display(self) -> str:
        lab = self.label or self.name
        unit = f" ({self.unit})" if self.unit else ""
        return f"{lab}: {self.name}{unit}"


@dataclass
class CVIOutput:
    name: str
    path: Path | None
    label: str = ""
    description: str = ""
    model: str = ""
    matrix_version: str = ""
    created_at: str = ""
    higher_is_worse: bool = True
    columns: list[CVIColumn] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def display(self) -> str:
        return self.label or self.name


def load_features_from_rows(raw: list[dict[str, Any]]) -> list[Feature]:
    """Build Feature objects from JSON rows (safe after Streamlit cache)."""
    out: list[Feature] = []
    for r in raw:
        out.append(Feature(
            column=r["column"],
            block=r.get("block", "") or "",
            component=r.get("component", "") or "",
            indicator=r.get("indicator", "") or "",
            unit=r.get("unit", "") or "",
            source=r.get("source", "") or "",
            note=r.get("note", "") or "",
            n_obs=int(r.get("n_obs") or 0),
            n_cells=int(r.get("n_cells") or 0),
            observed_frac=float(r.get("observed_frac") or 0.0),
            mean=r.get("mean"),
            min=r.get("min"),
            max=r.get("max"),
            source_id=str(r.get("source_id") or ""),
            provider=str(r.get("provider") or ""),
            product=str(r.get("product") or ""),
            year=str(r.get("year") or ""),
            native_resolution=str(r.get("native_resolution") or ""),
            grid_resolution=str(r.get("grid_resolution") or "100 m"),
            crs=str(r.get("crs") or "EPSG:3035"),
            license=str(r.get("license") or ""),
            resampling=str(r.get("resampling") or ""),
            inventory_id=str(r.get("inventory_id") or ""),
            url=str(r.get("url") or ""),
        ))
    return out


def load_features(path: Path | None = None) -> list[Feature]:
    p = path or FEATURES_JSON
    if not p.exists():
        return []
    return load_features_from_rows(json.loads(p.read_text()))


def load_sources(path: Path | None = None) -> list[DataSource]:
    p = path or SOURCES_JSON
    if not p.exists():
        return []
    raw = json.loads(p.read_text())
    out: list[DataSource] = []
    for r in raw:
        out.append(DataSource(
            id=str(r.get("id") or ""),
            title=str(r.get("title") or ""),
            provider=str(r.get("provider") or ""),
            inventory_id=str(r.get("inventory_id") or ""),
            year=str(r.get("year") or ""),
            native_resolution=str(r.get("native_resolution") or ""),
            grid_resolution=str(r.get("grid_resolution") or "100 m"),
            crs=str(r.get("crs") or "EPSG:3035"),
            license=str(r.get("license") or ""),
            resampling=str(r.get("resampling") or ""),
            coverage=str(r.get("coverage") or ""),
            description=str(r.get("description") or ""),
            url=str(r.get("url") or ""),
            product=str(r.get("product") or ""),
            feature_count=int(r.get("feature_count") or 0),
            columns=list(r.get("columns") or []),
        ))
    return out


CVI_CACHE_PREFIXES: dict[str, str] = {
    "cvi_v2_stat": "cvi_stat__",
    "cvi_v2_sae": "cvi_sae__",
}

_SYNTHETIC_CVI_META: dict[str, dict[str, Any]] = {
    "cvi_v2_stat": {
        "label": "CVI v2 — IPCC Pillar Composite (E + S - AC)",
        "description": (
            "Target-free domain-balanced composite across 12 curated constructs "
            "(3 EXP, 4 SEN, 5 AC) fit on non-holdout DE (excluding MV+Sachsen). "
            "Includes separate HYRAS heat/rainfall hazards and Phi(z) risk scores."
        ),
        "model": "ipcc_domain_composite",
        "matrix_version": "v2",
    },
    "cvi_v2_sae": {
        "label": "CVI v2 — Polarity-Anchored TopK SAE (m=256, k=16, 3-seed)",
        "description": (
            "Masked block-weighted TopK SAE trained on non-holdout DE (MV+Sachsen frozen). "
            "Atom polarity anchored via domain-balanced decoder projections onto manifest "
            "EXP/SEN/AC indicators; includes 3-seed epistemic UQ and HYRAS risk."
        ),
        "model": "topk_sae_m256_k16_3seed",
        "matrix_version": "v2",
    },
}


def exclude_cvi_features(features: list[Feature]) -> list[Feature]:
    """Return input/hazard features excluding derived CVI columns (block == 'cvi')."""
    return [f for f in features if f.block != "cvi"]


def feature_blocks(features: list[Feature]) -> list[str]:
    order = ["cvi", "hazard", "aef", "censA", "censB", "grid", "clms", "lst", "admin"]
    present = {f.block for f in features if f.block}
    return [b for b in order if b in present] + sorted(present - set(order))


def feature_components(features: list[Feature]) -> list[str]:
    comps = sorted({f.component for f in features if f.component})
    return comps


def filter_features(
    features: list[Feature],
    blocks: list[str] | None = None,
    components: list[str] | None = None,
) -> list[Feature]:
    out = features
    if blocks:
        out = [f for f in out if f.block in blocks]
    if components:
        out = [f for f in out if f.component in components]
    return out


def _infer_kind(con, path: Path, col: str, declared: str | None) -> str:
    if declared in ("continuous", "categorical"):
        return declared
    import duckdb  # noqa: F401 — con is duckdb connection

    info = con.execute(f"""
        SELECT
          any_value(typeof("{col}")) AS t,
          count(DISTINCT "{col}") AS nuniq,
          count("{col}") AS nobs
        FROM read_parquet('{path.as_posix()}')
    """).fetchone()
    dtype = str(info[0]).lower()
    nuniq = int(info[1] or 0)
    if "varchar" in dtype or "string" in dtype:
        return "categorical"
    if ("int" in dtype or "utinyint" in dtype or "usmallint" in dtype) and nuniq <= 50:
        return "categorical"
    if nuniq <= 50 and nuniq > 0 and nuniq <= max(2, int(0.01 * (info[2] or 1))):
        # sparse discrete — still prefer continuous for floats
        if "float" in dtype or "double" in dtype or "decimal" in dtype:
            return "continuous"
        return "categorical"
    return "continuous"


def discover_cvi_outputs(
    folder: Path | None = None,
    cached_features: list[Feature] | None = None,
) -> list[CVIOutput]:
    """Scan data/cvi_outputs/ for parquet + optional meta.json.

    When ``cached_features`` (from features.json) is provided, matching
    continuous columns are linked via ``cache_column`` so the app can serve
    them from the fast pre-aggregated cache, and missing parquets for
    known CVI v2 outputs fall back to cached-only entries.
    """
    import duckdb

    root = folder or CVI_OUTPUTS
    root.mkdir(parents=True, exist_ok=True)
    results: list[CVIOutput] = []
    con = duckdb.connect()

    cached_cvi_by_col: dict[str, Feature] = {
        f.column: f for f in (cached_features or []) if f.block == "cvi"
    }
    cache_mtimes = [
        p.stat().st_mtime for p in (CELLS_100M, AGG_KREIS) if p.exists()
    ]
    cache_mtime = min(cache_mtimes) if cache_mtimes else 0.0

    def _cvi_priority_name(stem: str) -> tuple[int, str]:
        s = stem.lower()
        if s == "cvi_v2_stat":
            return (0, s)
        if s == "cvi_v2_sae":
            return (1, s)
        if s.startswith("demo"):
            return (99, s)
        return (10, s)

    seen_stems: set[str] = set()
    for pq_path in sorted(root.glob("*.parquet"), key=lambda p: _cvi_priority_name(p.stem)):
        name = pq_path.stem
        meta_path = pq_path.with_suffix(".meta.json")
        meta: dict[str, Any] = {}
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text())
            except json.JSONDecodeError:
                meta = {}

        try:
            cols = [c[0] for c in con.execute(
                f"DESCRIBE SELECT * FROM read_parquet('{pq_path.as_posix()}')"
            ).fetchall()]
        except Exception:
            continue
        if "east_ll" not in cols or "north_ll" not in cols:
            continue
        score_cols = [c for c in cols if c not in ("east_ll", "north_ll", "gitter_id")]
        if not score_cols:
            continue

        prefix = CVI_CACHE_PREFIXES.get(name, "")
        cache_fresh = cache_mtime > 0.0 and pq_path.stat().st_mtime <= cache_mtime
        col_meta = meta.get("columns") or {}
        cvi_cols: list[CVIColumn] = []
        for c in score_cols:
            cm = col_meta.get(c) or {}
            kind = _infer_kind(con, pq_path, c, cm.get("kind"))
            candidate_cache = f"{prefix}{c}" if prefix else ""
            cache_col = (
                candidate_cache
                if (cache_fresh and candidate_cache in cached_cvi_by_col and kind == "continuous")
                else ""
            )
            cvi_cols.append(CVIColumn(
                name=c,
                label=str(cm.get("label") or c),
                unit=str(cm.get("unit") or ""),
                kind=kind,
                cache_column=cache_col,
            ))

        seen_stems.add(name)
        results.append(CVIOutput(
            name=name,
            path=pq_path,
            label=str(meta.get("label") or name),
            description=str(meta.get("description") or ""),
            model=str(meta.get("model") or ""),
            matrix_version=str(meta.get("matrix_version") or ""),
            created_at=str(meta.get("created_at") or ""),
            higher_is_worse=bool(meta.get("higher_is_worse", True)),
            columns=cvi_cols,
            meta=meta,
        ))

    # Fallback: synthesize CVIOutput from cached features.json if parquet is absent
    if cached_cvi_by_col:
        for stem, prefix in CVI_CACHE_PREFIXES.items():
            if stem in seen_stems:
                continue
            matching = [
                f for f in (cached_features or [])
                if f.block == "cvi" and f.column.startswith(prefix)
            ]
            if not matching:
                continue
            smeta = _SYNTHETIC_CVI_META.get(stem, {})
            cvi_cols = [
                CVIColumn(
                    name=f.column[len(prefix):],
                    label=f.indicator or f.column[len(prefix):],
                    unit=f.unit,
                    kind="continuous",
                    cache_column=f.column,
                )
                for f in matching
            ]
            results.append(CVIOutput(
                name=stem,
                path=None,
                label=str(smeta.get("label") or stem),
                description=str(smeta.get("description") or ""),
                model=str(smeta.get("model") or ""),
                matrix_version=str(smeta.get("matrix_version") or ""),
                higher_is_worse=True,
                columns=cvi_cols,
            ))

    results.sort(key=lambda c: _cvi_priority_name(c.name))
    return results


CVI_CONTRACT_HELP = """
**CVI drop-in contract**

1. Write a Parquet to `data/cvi_outputs/<name>.parquet` with columns:
   - `east_ll`, `north_ll` (int, canonical 100 m SW-corner keys)
   - one or more score columns
2. Optional `data/cvi_outputs/<name>.meta.json` with label, description,
   model, matrix_version, higher_is_worse, and per-column metadata.
3. Restart / refresh the app — new files are discovered automatically.
   No cache rebuild is required.
"""
