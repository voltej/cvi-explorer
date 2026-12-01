#!/usr/bin/env python3
"""Plain-language English guide to both target-free CVI v2 indices."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from lib.paths import ATOM_ATLAS_FALLBACK, ATOM_ATLAS_JSON  # noqa: E402

st.set_page_config(
    page_title="CVI Guide",
    page_icon="🌱",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def _load_atom_atlas() -> list[dict]:
    for path in (ATOM_ATLAS_JSON, ATOM_ATLAS_FALLBACK):
        if path.exists():
            return json.loads(path.read_text())
    return []


def _short_col(col: str) -> str:
    parts = col.split("__")
    return "__".join(parts[-2:]) if len(parts) >= 2 else col


def _render_osm_section() -> None:
    with st.expander("OpenStreetMap layers: where they come from & what they mean", expanded=False):
        st.markdown(
            """
The **6 OpenStreetMap (OSM) layers** in the `grid` block come from **Geofabrik's free shapefile
extracts** (`download.geofabrik.de`). Because Geofabrik discontinued the single nationwide
`germany-latest-free.shp.zip`, the ingest pipeline downloads the newest dated `*-free.shp.zip`
for each of the **16 German Bundesländer** plus **Czechia** and rasterizes three layers onto the
100 m grid:

- **`gis_osm_pois_free_1`** (points of interest)
- **`gis_osm_landuse_a_free_1`** (land-use polygons)
- **`gis_osm_water_a_free_1`** (water polygons)

Features are selected by OSM `fclass`:
- **Health amenities (`A06`):** `hospital`, `clinic`, `doctors`, `dentist`, `pharmacy`
- **Cooling POIs (`A07`):** `fountain`, `swimming_pool`, `water_tower`
- **Green land use (`A07`):** `park`, `forest`, `grass`, `meadow`, `recreation_ground`,
  `nature_reserve`, `orchard`, `scrub`
- **Water (`A07`):** all polygons in `gis_osm_water_a_free_1`

| Column | Meaning | Vulnerability direction |
|---|---|---|
| `grid__a06_health_count` | Number of health facilities inside the 100 m cell | `−1` (more lowers vulnerability) |
| `grid__a06_health_dist_m` | Straight-line distance (m) to the nearest cell with a health facility | `+1` (farther raises vulnerability) |
| `grid__a07_cooling_count` | Number of cooling POIs (`fountain`, `swimming_pool`, `water_tower`) in the cell | `−1` (more lowers vulnerability) |
| `grid__a07_cooling_dist_m` | Distance (m) to the nearest cooling POI, green area, or water body | `+1` (farther raises vulnerability) |
| `grid__a07_green_presence` | `1` if any green land-use polygon touches the cell, else `0` | `−1` (presence lowers vulnerability) |
| `grid__a07_water_presence` | `1` if any water polygon touches the cell, else `0` | `−1` (presence lowers vulnerability) |

*(In the model matrix, count and distance columns receive a `log1p` transform.)*

**Things to keep in mind:**
- **Cooling count vs. cooling distance:** `a07_cooling_count` counts only POIs (`fountain`,
  `swimming_pool`, `water_tower`), while `a07_cooling_dist_m` measures distance to those POIs
  **plus** green land use and water bodies — so a cell can have `cooling_count = 0` and
  `cooling_dist_m = 0`.
- **`water_tower` inclusion:** `water_tower` is included in the cooling POI class list (a minor
  tagging artifact, as water towers do not directly provide cooling).
- **Border edge effect:** Only Germany and Czechia are downloaded, so cells along borders with
  Poland, Austria, Switzerland, France, Luxembourg, Belgium, the Netherlands, or Denmark cannot
  "see" hospitals or parks just across the border.
- **Snapshot timing & license:** Each run pulls Geofabrik's latest available dated archive per
  state; OSM data is licensed under **ODbL (share-alike)**, which applies to derived layers if
  redistributed.
"""
        )


def _render_atom_atlas_section() -> None:
    st.markdown("---")
    st.header("3. What the TopK SAE autoencoder has learned (Atom Atlas)")
    st.markdown(
        """
During training, the TopK Sparse Autoencoder learns a dictionary of **256 recurring neighborhood
patterns ("atoms")** from the 149 cleaned features — without ever seeing a vulnerability target.
Each 100 m cell is reconstructed using at most **16 active atoms (`k = 16`)**.
"""
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total dictionary atoms", "256", "k = 16 active per cell")
    with c2:
        st.metric("Kept in Seed 0", "152", "139 & 147 in Seeds 1–2")
    with c3:
        st.metric("Train weighted MSE", "0.103–0.109", "non-holdout DE")
    with c4:
        st.metric("Holdout weighted MSE", "0.091–0.096", "MV + Saxony (no overfitting)")

    st.markdown(
        """
- **Common atoms (`> 5%` of cells, 82 atoms in Seed 0)** mostly capture broad landscape and
  settlement types from the 64 AlphaEarth satellite bands (`aef__A00`–`A63`) and housing structure.
  Many carry small vulnerability weights.
- **Rare atoms (`< 1%` of cells, 26 atoms in Seed 0)** pick out sharp urban or social hotspots —
  such as unemployment/SGB-II clusters, hot terraced housing, or dense blocks far from green space —
  and carry the largest vulnerability weights (`alpha`).
"""
    )

    with st.expander("Notable learned patterns in Seed 0 (examples)", expanded=False):
        st.markdown(
            """
| Direction | Atom | Fires in | `alpha` | Main decoder loadings & top-1% cell profile |
|---|---|---:|---:|---|
| Raises vuln | `203` Sealed hot city | 18.5% | `+0.143` | `imperviousness_density` (+0.29), urban AlphaEarth dims; top 1%: impervious `+2.3 z`, summer LST `+1.7 z`, tree cover `−0.8 z` |
| Raises vuln | `129` Deprivation hotspot | 0.2% | `+0.170` | `ba_sgb2_rate` (+0.56), `ba_unemployment_rate` (+0.52); top 1%: unemployment `+3.0 z`, SGB-II `+3.1 z` |
| Raises vuln | `016` Non-EU residents | 12.8% | `+0.104` | `Auslaenderanteil_nichtEU` (+0.79), `AnteilAuslaender` (+0.51) |
| Raises vuln | `180` Urban heat island | 1.1% | `+0.126` | `lst__summer_p90` (+0.35), AlphaEarth urban dims; top 1%: summer LST `+2.0 z` |
| Raises vuln | `126` Hot terraced housing | 0.6% | `+0.238` | `lst__summer_p90` (+0.25), `ZFH_Reihenhaus__share` (+0.18), minus detached houses (`−0.34`) |
| Raises vuln | `075` Dense, far from green | 0.5% | `+0.258` | JRC/Census population, building count, `a07_cooling_dist_m`; minus `a07_green_presence` (`−0.26`) |
| Lowers vuln | `174` Forest & canopy | 20.0% | `−0.125` | `clms__tree_cover_density` (+0.41); top 1%: tree cover `+3.4 z`, summer LST `−1.5 z` |
| Lowers vuln | `179` Spacious housing | 22.4% | `−0.127` | `durchschnFlaechejeBew` (+0.91); minus summer LST (`−0.16`) |
| Lowers vuln | `107` Prosperous & green | 44.8% | `−0.148` | `a07_green_presence` (+0.22); minus unemployment (`−0.42`) and SGB-II (`−0.36`) |
| Lowers vuln | `085` Owner-occupied suburbs | 3.8% | `−0.120` | `Eigentuemerquote` (+0.41), `FreiEFH__share` (+0.39); minus `a06_health_dist_m` (`−0.40`) |
| Lowers vuln | `250` Near health care | 1.1% | `−0.140` | `a06_health_count` (+0.20); minus `a06_health_dist_m` (`−0.90`) |
| Neutral | `152` Generic land cover | 94.3% | `+0.059` | AlphaEarth bands only (background reconstruction atom) |
"""
        )

    atlas = _load_atom_atlas()
    if atlas:
        st.subheader("Interactive Atom Atlas explorer (Seed 0)")
        f1, f2, f3 = st.columns([2, 2, 1])
        with f1:
            direction_filter = st.selectbox(
                "Filter by direction",
                [
                    "All atoms",
                    "Raises vulnerability (alpha > 0)",
                    "Lowers vulnerability (alpha < 0)",
                    "Dropped / inactive",
                ],
                index=0,
            )
        with f2:
            search_q = st.text_input(
                "Search atom ID or feature name (e.g. `ba_sgb2`, `summer_p90`, `129`)",
                "",
            )
        with f3:
            kept_only = st.checkbox("Kept only", value=True)

        rows = []
        filtered_atoms = []
        ql = search_q.strip().lower()
        for r in atlas:
            if kept_only and not r["kept_for_index"]:
                continue
            if direction_filter == "Raises vulnerability (alpha > 0)" and r["alpha_vuln"] <= 0:
                continue
            if direction_filter == "Lowers vulnerability (alpha < 0)" and r["alpha_vuln"] >= 0:
                continue
            if direction_filter == "Dropped / inactive" and r["kept_for_index"]:
                continue
            pos_str = ", ".join(
                f"{_short_col(x['column'])} ({x['weight']:+.2f})"
                for x in r["top_pos_loadings"][:3]
            )
            neg_str = ", ".join(
                f"{_short_col(x['column'])} ({x['weight']:+.2f})"
                for x in r["top_neg_loadings"][:3]
            )
            if ql:
                haystack = (
                    f"{r['atom_id']:03d} "
                    + " ".join(x["column"] for x in r["top_pos_loadings"])
                    + " "
                    + " ".join(x["column"] for x in r["top_neg_loadings"])
                ).lower()
                if ql not in haystack:
                    continue
            filtered_atoms.append(r)
            rows.append({
                "atom_id": f"{r['atom_id']:03d}",
                "kept": r["kept_for_index"],
                "fire_%": round(100.0 * r["fire_rate"], 2),
                "alpha": round(r["alpha_vuln"], 3),
                "r_stat(V)": round(r["spearman_with_stat"]["cvi_vuln"], 3),
                "u_exp": round(r["u_exp"], 3),
                "u_sen": round(r["u_sen"], 3),
                "u_ac": round(r["u_ac"], 3),
                "top_positive_loadings": pos_str,
                "top_negative_loadings": neg_str,
            })

        if rows:
            df_atoms = pd.DataFrame(rows).sort_values(
                by="alpha", key=lambda s: s.abs(), ascending=False
            )
            st.dataframe(df_atoms, hide_index=True, width="stretch")
            st.caption(f"Showing {len(rows)} / {len(atlas)} atoms (sorted by |alpha|).")

            pick_labels = [
                f"Atom {r['atom_id']:03d} (alpha={r['alpha_vuln']:+.3f}, "
                f"fire={100*r['fire_rate']:.1f}%)"
                for r in sorted(filtered_atoms, key=lambda x: abs(x["alpha_vuln"]), reverse=True)
            ]
            sorted_filtered = sorted(
                filtered_atoms, key=lambda x: abs(x["alpha_vuln"]), reverse=True
            )
            sel_i = st.selectbox(
                "Inspect single atom",
                range(len(pick_labels)),
                format_func=lambda i: pick_labels[i],
            )
            atom = sorted_filtered[sel_i]
            d1, d2, d3 = st.columns(3)
            with d1:
                st.markdown("**Top + decoder loadings**")
                st.dataframe(
                    pd.DataFrame([
                        {"feature": x["column"], "weight": round(x["weight"], 4)}
                        for x in atom["top_pos_loadings"]
                    ]),
                    hide_index=True,
                    width="stretch",
                )
            with d2:
                st.markdown("**Top − decoder loadings**")
                st.dataframe(
                    pd.DataFrame([
                        {"feature": x["column"], "weight": round(x["weight"], 4)}
                        for x in atom["top_neg_loadings"]
                    ]),
                    hide_index=True,
                    width="stretch",
                )
            with d3:
                st.markdown("**Pillar projections & Top-1% cell profile (z)**")
                st.json({
                    "kept_for_index": atom["kept_for_index"],
                    "fire_rate": round(atom["fire_rate"], 4),
                    "u_exp": round(atom["u_exp"], 4),
                    "u_sen": round(atom["u_sen"], 4),
                    "u_ac": round(atom["u_ac"], 4),
                    "alpha_vuln": round(atom["alpha_vuln"], 4),
                    "spearman_with_stat": {
                        k: round(v, 3) for k, v in atom["spearman_with_stat"].items()
                    },
                    "top1pct_z_profile": {
                        k: (round(v, 2) if v is not None else None)
                        for k, v in atom["top1pct_z_profile"].items()
                    },
                })
        else:
            st.info("No atoms match the current filter.")

    with st.expander("Caveats when interpreting learned atoms", expanded=False):
        st.markdown(
            """
- **Decoder sign vs. cell profile:** An atom's `alpha` comes from its *decoder direction*, not
  from what its activating cells look like. For example, Atom `104` has a large negative loading on
  population (`−0.89`), giving it `alpha = −0.112`, even though its top-1% cells are hot and
  sealed (`summer_p90 +1.3 z`, `imperviousness +1.7 z`). It acts as a residual correction term on
  top of other active atoms rather than representing a standalone place type.
- **Zero-firing atoms are dropped:** Several atoms with large raw `alpha` (e.g. `028`, `065`,
  `245`, `063`) fire in `0.0%` of cells and are excluded (`kept_for_index = False`), so they do not
  affect `cvi_vuln`.
- **Atom IDs are seed-specific:** Seeds 1 and 2 learn their own independent dictionaries; only the
  3-seed averaged `cvi_vuln` is directly comparable across seeds.
"""
        )


def _render_heat_vs_rain_section() -> None:
    st.markdown("---")
    st.header("4. Heat Risk vs. Heavy-Rain Risk (`risk_heat` vs. `risk_rain`)")
    st.markdown(
        """
Both **`risk_heat`** and **`risk_rain`** (in both `cvi_v2_stat` and `cvi_v2_sae`) combine the
**exact same vulnerability score (`cvi_vuln`)** with a separate climate hazard composite from DWD
HYRAS (averaged over **1991–2025** on the 1 km HYRAS grid and replicated to each 100 m cell):

$$
\\text{risk} = 100 \\times \\sqrt{\\Phi(\\text{cvi\\_vuln}) \\cdot \\Phi(\\text{haz})}
$$

Here $\\Phi(\\cdot)$ is the standard normal cumulative distribution function (mapping z-scores onto a
0–1 scale, roughly like a percentile). Because it uses a **geometric mean**, a cell only scores
near **100** when **both** vulnerability and hazard are high:

| $\\Phi(\\text{vuln})$ \\ $\\Phi(\\text{hazard})$ | Low hazard (`0.1`) | Median hazard (`0.5`) | High hazard (`0.9`) |
|---|---:|---:|---:|
| **High vulnerability (`0.9`)** | `30` | `67` | **`90`** |
| **Median vulnerability (`0.5`)** | `22` | `50` | `67` |
| **Low vulnerability (`0.1`)** | `10` | `22` | `30` |

### Why `risk_rain` and `risk_heat` differ on the map
The vulnerability score `cvi_vuln` does not change between the two layers — only the HYRAS hazard
indices change:

| | `risk_heat` (`haz_heat`) | `risk_rain` (`haz_rain`) |
|---|---|---|
| **HYRAS inputs (1991–2025)** | 5 indices: `hot_days`, `heatwave_days_3d`, `tropical_nights`, `tasmax_p99`, `wsdi` | 4 indices: `rx1day`, `rx5day`, `r20mm`, `r95ptot` |
| **Geographic pattern** | Peaks in **warm lowlands** (Upper Rhine, Rhine-Main, Rhineland, eastern lowlands) | Peaks in **uplands & orographic foothills** (Alpine foothills, Black Forest, Erzgebirge, Harz) |

> **Important caveat for Heavy-Rain Risk (`risk_rain`):** `cvi_vuln` was designed primarily around
> heat vulnerability (tree canopy, green/blue cooling, heating stock, health access). Its only
> rain-relevant physical feature is **surface imperviousness** (`clms__imperviousness_density`). It
> does **not** include floodplains, terrain slope, topographic sinks, storm-sewer capacity, or
> basement exposure. Consequently, `risk_rain` shows **general social/physical vulnerability crossed
> with extreme rainfall climatology** — it is **not** a pluvial flood-hazard model.
"""
    )


def main() -> None:
    st.title("Guide to the Climate Vulnerability Indices (CVI v2)")
    st.markdown(
        """
This page explains—in plain, non-technical language—the **two target-free 100 × 100 m
Climate Vulnerability Indices for Germany** shown in the explorer under
**Source = `CVI indices`** (alongside the raw inputs and 12 **`hazard`** climate layers under
**Source = `Features`**).
"""
    )

    with st.container(border=True):
        st.subheader("A garden analogy: what does a “target-free” index mean?")
        st.markdown(
            """
Imagine looking over a large garden or neighborhood before a summer heatwave or a heavy
downpour arrives. An experienced gardener **does not wait for plants to wilt or beds to
flood** before spotting which corners are most at risk. You can tell ahead of time from
the site itself:

- **Where does the sun beat down hardest on stone and pavement?** *(Exposure)*
- **Where are the most delicate seedlings—or older, isolated, or low-income residents?** *(Sensitivity)*
- **Where do mature shade trees, good insulation, water, and nearby clinics help people cope?** *(Adaptive Capacity)*

That is what **“target-free”** means here: neither index is fitted to historical mortality
or hospital-admission statistics (which do not exist at 100 m resolution). Instead, both
build a picture of vulnerability directly from landscape, building, and demographic traits.
"""
        )

    st.markdown("---")
    st.header("1. What data are the indices built from?")

    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.metric("Inhabited 100 × 100 m cells", "3,142,763", "1 cell = 1 hectare")
    with col_b:
        st.metric("Input features (v1 → v2)", "241 → 149", "cleaned & deduplicated")
    with col_c:
        st.metric("HYRAS climate hazards", "12 layers", "held separate from vulnerability")

    st.markdown(
        """
Every cell sits on the European **INSPIRE 100 × 100 m grid** (`EPSG:3035`). One cell covers
**1 hectare** (about a city block or a small allotment). The map covers all **3.14 million
cells** across Germany where the 2022 Census records residents or buildings.

### From 241 raw columns to 149 clean features (`matrix v2`)
The original feature store combines **241 layers** from seven sources:
1. **`aef` (64 layers) — AlphaEarth Foundations satellite embeddings (2024):** 10 m satellite
   imagery averaged to 100 m and summarized into 64 numbers describing street layout, roof
   geometry, courtyard greenery, farmland, woodland, and water.
2. **`censA` + `censB` (81 + 84 layers) — German Census 2022 (100 m):** age structure,
   single-person and senior-only households, country of birth, building age and type,
   heating system and energy source, living space per person, home ownership, vacancy, and rent.
3. **`grid` (7 layers) — JRC/Eurostat Population (2021) & OpenStreetMap:** resident counts plus
   nearby hospitals, clinics, pharmacies (`a06_health_*`), parks, forests, drinking fountains,
   and water bodies (`a07_*`).
4. **`clms` (2 layers) — Copernicus High-Resolution Layers:** percent sealed/paved surface
   (`imperviousness_density`, 2018) and percent tree canopy cover (`tree_cover_density`, 2015).
5. **`lst` (1 layer) — Landsat 8/9 Land Surface Temperature (summer 2023):** 90th-percentile
   clear-sky summer surface temperature (°C) — a direct measure of urban heat islands.
6. **`admin` (2 layers) — Federal Employment Agency (BA, 2024):** municipal unemployment rate
   (`S06`) and SGB-II welfare recipients per resident (`S07`).

Before computing the `v2` indices, the 241 columns were cleaned down to **149 features**:
duplicate census tables (`censB`) and redundant totals were removed, Census `< 3` cell-suppression
biases were fixed, invalid Copernicus flag codes (`> 100`) were masked out, and SGB-II welfare
counts were converted to per-resident rates. Standardization and model fitting excluded two
holdout states (**Mecklenburg-Vorpommern** and **Saxony**) to test geographic transferability.

### 12 DWD HYRAS climate hazard layers (`hazard` block)
The German Weather Service (DWD) provides **12 long-term climate hazard layers** in the `hazard` block:
- **7 heat indicators:** hot days >= 30 °C (`hot_days`), 3-day heatwaves (`heatwave_days_3d`),
  tropical nights >= 20 °C (`tropical_nights`), summer days >= 25 °C (`summer_days`),
  extreme daily highs (`tasmax_p99`), warm-day share (`tx90p`), and warm spell duration (`wsdi`).
- **5 heavy-rain indicators:** days >= 10 mm (`r10mm`) and >= 20 mm (`r20mm`),
  maximum 1-day downpour (`rx1day`), 5-day rainfall (`rx5day`), and extreme rain total (`r95ptot`).

**Why are HYRAS hazards kept separate from vulnerability?**
Just as a gardener separates *how fragile a greenhouse is* (vulnerability) from *how often hail
storms hit the valley* (hazard), the IPCC framework keeps social/physical vulnerability and
climate hazard apart. They are combined only at the end into **Heat Risk (`risk_heat`)** and
**Heavy-Rain Risk (`risk_rain`)**.
"""
    )

    _render_osm_section()

    st.markdown("---")
    st.header("2. Two target-free indices side by side")

    tab_stat, tab_sae = st.tabs([
        "Index 1: IPCC Pillar Composite (cvi_v2_stat)",
        "Index 2: Polarity-Anchored TopK SAE (cvi_v2_sae)",
    ])

    with tab_stat:
        st.subheader("IPCC Pillar Composite (`cvi_v2_stat`)")
        st.markdown(
            """
#### What does it measure?
A **transparent, rule-based geographic index** built directly from the IPCC equation:

> **Vulnerability = Exposure + Sensitivity − Adaptive Capacity**

Every indicator weight and direction is explicitly defined in advance, so you can trace any
cell's score straight back to its underlying measurements.

#### Which layers go into it?
It combines **46 explicitly signed indicators** grouped into **12 balanced domains**:
1. **Exposure (`EXP`, 3 domains):**
   - *Population density:* Census 2022 and JRC/Eurostat 2021 counts.
   - *Surface sealing:* percent impervious/paved ground (`imperviousness_density`).
   - *Surface temperature:* summer Landsat surface heat (`lst__summer_p90`).
2. **Sensitivity (`SEN`, 4 domains):**
   - *Vulnerable age groups:* residents aged 65+, 75+, and young children under 5.
   - *Social isolation:* senior-only households, 1-person households, and small household size.
   - *Language / institutional barriers:* non-EU foreign nationals and foreign-born residents.
   - *Economic deprivation:* municipal unemployment rate and SGB-II welfare rate.
3. **Adaptive Capacity (`AC`, 5 domains — protective factors):**
   - *Building thermal quality:* post-2000 insulated buildings and detached homes protect; pre-1979 stock and large 13+ unit apartment blocks overheat more easily.
   - *Heating / cooling proxy:* heat pumps and district heating raise capacity; coal/oil/stove heating or unheated dwellings signal lower capacity.
   - *Space & tenure:* larger living area per person and owner-occupancy help; high vacancy signals disinvestment.
   - *Medical access:* nearby health facilities and shorter distance to care.
   - *Green & blue cooling:* tree canopy cover, parks, water bodies, and shorter distance to cooling spaces.

#### How is it calculated in plain language?
1. **Put layers on one scale:** Degrees Celsius, meters, and percentages are converted to
   *z-scores* (how many standard deviations above or below the German average a cell sits).
2. **Align directions:** Protective traits (e.g. tree cover, living space) reduce vulnerability;
   stressors (e.g. hot pavement, elderly isolation) increase it.
3. **Balance the 12 domains:** Averaging inside each domain first ensures that 5 age-bracket
   columns do not outweigh the single summer temperature layer.
4. **Combine pillars & hazards:** Domains average into **`exp_score`**, **`sen_score`**, and
   **`ac_score`**, combine as `EXP + SEN − AC` into **`cvi_vuln`**, and cross with the HYRAS
   layers to yield **`risk_heat`** and **`risk_rain`**.
"""
        )

    with tab_sae:
        st.subheader("Polarity-Anchored TopK Sparse Autoencoder (`cvi_v2_sae`)")
        st.markdown(
            """
#### What does it measure?
A **machine-learning dictionary index** (*TopK Sparse Autoencoder*) that reads the full
neighborhood signature—census, thermal, green/blue, labour, and satellite imagery together—and
automatically discovers **256 recurring landscape and urban archetypes** (such as *dense historic
core with little shade*, *leafy single-family suburb with heat pumps*, or *older apartment
block with higher unemployment*).

#### Which layers go into it?
It uses **all 149 cleaned `v2` features simultaneously**, including **all 64 AlphaEarth satellite
bands**. Satellite embeddings let the model capture physical building form, courtyards, and
micro-greenery even where Census disclosure rules omit small counts.

#### How `cvi_vuln` is calculated step by step
1. **Masked & block-weighted reconstruction:** During unsupervised training on non-holdout
   Germany (MV + Saxony excluded), missing Census fields are masked out (`observed_mask`) and
   each block is weighted by $1/\\sqrt{d_b}$ so 64 satellite bands do not drown out temperature,
   labour, or OSM data. For each cell, the encoder keeps only the **top 16 of 256 atoms (`k = 16`)**.
2. **Domain-balanced pillar matrix (`P`):** The manifest assigns each signed feature a weight
   `sign / (n_domains_in_pillar × n_features_in_domain)` across `EXP`, `SEN`, and `AC` (with `AC`
   flipped so `+AC` means stronger protection).
3. **Polarity anchoring (`alpha = u_exp + u_sen − u_ac`):** Each atom's decoder direction `W_dec`
   is projected onto `P` to measure how strongly that atom expresses Exposure, Sensitivity, and
   Adaptive Capacity. Atoms with `|alpha| < 0.01` or firing rate `< 0.1%` are dropped.
4. **Three independent seeds:** A cell's raw score is its active atom weights summed via
   `encode(x) @ alpha`, standardized on non-holdout cells. Averaging 3 random seeds and
   re-standardizing gives **`cvi_vuln`**; their spread gives **`cvi_uq_std`** (epistemic
   uncertainty); and **`dominant_atom`** records which single atom contributed most at each cell.

*Both target-free indices use the exact same manifest signs and agree strongly across Germany
(Spearman rank correlation **0.88 at 100 m** and **0.95 at Kreis level**). `cvi_v2_stat` scores
features directly, whereas TopK SAE scores learned combinations of features.*
"""
        )

    _render_atom_atlas_section()
    _render_heat_vs_rain_section()

    st.markdown("---")
    st.header("5. What do the numbers and colors mean?")

    st.markdown(
        """
| Layer type | Example columns | Typical range | What the number means | Auto color scale |
|---|---|---|---|---|
| **Vulnerability / Exposure / Sensitivity (z-score)** | `cvi_vuln`, `exp_score`, `sen_score`, `exp_sae`, `sen_sae` | roughly **−3 to +3** *(mean = 0)* | **`0`** = German average · **negative (`< 0`)** = lower stress / vulnerability · **positive (`> 0`)** = above-average vulnerability | **`RdBu`** *(blue = low, red = high)* |
| **Adaptive Capacity (protection)** | `ac_score`, `ac_sae` | roughly **−3 to +3** *(mean = 0)* | **Opposite direction (`+ = better`):** positive values mean **stronger protection** (more trees, newer housing, closer clinics) | **`RdYlGn`** *(red = weak, green = strong protection)* |
| **Vulnerability percentile** | `cvi_vuln_pct` | **0 to 100 %** | Germany-wide rank: **`90 %`** means more vulnerable than 90 % of inhabited cells | **`YlOrRd`** *(yellow → orange → dark red)* |
| **Heat Risk & HYRAS Heat Hazards** | `risk_heat`, `hyras__hot_days__mean`, `hyras__tropical_nights__mean` | **`0–100`** *(risk)* or **days / °C** | Combines vulnerability with HYRAS summer heat; near **100** = high vulnerability meeting severe heat | **`YlOrRd`** *(yellow → dark red)* |
| **Heavy-Rain Risk & HYRAS Rain Hazards** | `risk_rain`, `hyras__rx1day__mean`, `hyras__r20mm__mean` | **`0–100`** *(risk)* or **mm / days** | Combines vulnerability with HYRAS extreme rainfall; high values show where heavy downpours hit vulnerable areas | **`Blues`** *(light → dark blue)* |
| **Model uncertainty (TopK SAE)** | `cvi_uq_std` | **>= 0** *(typically ~0.10)* | Standard deviation across 3 random SAE runs: low = stable estimate, high = unusual feature mix | **`Viridis`** *(purple = certain → yellow = uncertain)* |
| **Dominant pattern (TopK SAE parquet)** | `dominant_atom` | category *(e.g. `A203(+EXP:imperviousness)`)* | Which learned archetype drives that cell (`+` increases vulnerability, `−` protects) | **Categorical colors** *(distinct pattern colors)* |
"""
    )

    with st.expander("Where do I find these layers in the app?", expanded=True):
        st.markdown(
            """
1. Open the main **CVI Feature Explorer** page from the sidebar.
2. **CVI indices (default):** Leave **Source = `CVI indices`** and pick either
   *CVI v2 — IPCC Pillar Composite* or *CVI v2 — Polarity-Anchored TopK SAE* (`cvi_vuln`,
   `risk_heat`, `risk_rain`, and pillars; plus `haz_heat`, `haz_rain`, and `dominant_atom` when
   the full `data/cvi_outputs/*.parquet` files are present).
3. **Input features & raw HYRAS hazards:** Switch **Source = `Features`** to browse the
   underlying blocks (`hazard`, `aef`, `censA`, `censB`, `grid`, `clms`, `lst`, `admin`) or
   search them in the **Feature catalog** page.
4. To inspect **100 × 100 m** cells, pick a **Focus Kreis** (e.g., *Konstanz (08335)*) and set
   **Aggregation level** to **`100 m`**. Click any region or cell on the map to open its full
   profile below.
"""
        )


main()
