#!/usr/bin/env python3
"""Plain-language English guide to both target-free CVI v2 indices."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="CVI Guide",
    page_icon="🌱",
    layout="wide",
)


def main() -> None:
    st.title("Guide to the Climate Vulnerability Indices (CVI v2)")
    st.markdown(
        """
This page explains—in plain, non-technical language—the **two target-free 100 × 100 m
Climate Vulnerability Indices for Germany** shown in the explorer (inside the **`cvi`**
feature block right alongside the 12 **`hazard`** climate layers, or by switching
**Source** to **`CVI outputs`**).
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

    st.markdown("---")
    st.header("2. Two target-free indices side by side")

    tab_stat, tab_sae = st.tabs([
        "Index 1: IPCC Pillar Composite (cvi_v2_stat)",
        "Index 2: Polarity-Anchored TopK SAE (cvi_v2_sae)",
    ])

    with tab_stat:
        st.subheader("IPCC Pillar Composite (`cvi_v2_stat` / `cvi_stat__*`)")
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
   **`ac_score`**, combine as `EXP + SEN − AC` into **`cvi_vuln`**, and cross with the 12 HYRAS
   layers to yield **`risk_heat`** and **`risk_rain`**.
"""
        )

    with tab_sae:
        st.subheader("Polarity-Anchored TopK Sparse Autoencoder (`cvi_v2_sae` / `cvi_sae__*`)")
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

#### How is it calculated in plain language?
1. **256 recurring archetypes ("atoms"):** Think of a field guide of **256 neighborhood patterns**.
   For each 1-hectare cell, the model picks up to the **16 best-matching patterns (`k = 16`)**
   to reconstruct that cell's data.
2. **Balanced & missing-aware training:** During learning, missing Census fields are masked out
   and block weights are balanced so 64 satellite bands do not drown out temperature or labour data.
3. **Polarity anchoring (no target needed):** Each discovered pattern is scored by checking the
   known Exposure, Sensitivity, and Adaptive Capacity features it loads on. Patterns combining hot
   pavement and social need get a positive vulnerability weight; patterns combining tree canopy and
   spacious housing get a protective weight.
4. **Three independent runs & uncertainty:** The model is trained **three times** from different
   random starts. Their average gives **`cvi_vuln`**, their spread gives **`cvi_uq_std`**
   (model uncertainty), and **`dominant_atom`** records which single archetype contributed most
   at each cell.

*Both target-free indices agree strongly across Germany (Spearman rank correlation **0.88 at 100 m**
and **0.95 at Kreis level**), with TopK SAE adding finer spatial structure and archetype labels.*
"""
        )

    st.markdown("---")
    st.header("3. What do the numbers and colors mean?")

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
| **Dominant pattern (`CVI outputs` only)** | `dominant_atom` | category *(e.g. `A203(+EXP:imperviousness)`)* | Which learned archetype drives that cell (`+` increases vulnerability, `−` protects) | **Categorical colors** *(distinct pattern colors)* |
"""
    )

    with st.expander("Where do I find these layers in the app?", expanded=True):
        st.markdown(
            """
1. Open the main **CVI Feature Explorer** page from the sidebar.
2. **Option A — side by side with HYRAS hazards:** Leave **Source = `Features`**. Under **Blocks**,
   you will see **`cvi`** right next to **`hazard`** (the 12 HYRAS layers). Select only `cvi` and
   `hazard` to compare both indices directly against hot days, tropical nights, and extreme rain.
3. **Option B — dedicated index view:** Switch **Source = `CVI outputs`** and pick either
   *CVI v2 — IPCC Pillar Composite* or *CVI v2 — Polarity-Anchored TopK SAE* (including the
   categorical `dominant_atom` layer).
4. To inspect **100 × 100 m** cells, pick a **Focus Kreis** (e.g., *Konstanz (08335)*) and set
   **Aggregation level** to **`100 m`**. Click any region or cell on the map to open its full
   profile below.
"""
        )


main()
