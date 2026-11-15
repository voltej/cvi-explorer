"""pydeck layers, colour scales, and legend helpers."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
import pandas as pd
import pydeck as pdk


# Sequential (low→high) and diverging palettes as RGB tuples
PALETTES = {
    "YlOrRd": [
        (255, 255, 204), (255, 237, 160), (254, 217, 118),
        (254, 178, 76), (253, 141, 60), (252, 78, 42),
        (227, 26, 28), (189, 0, 38), (128, 0, 38),
    ],
    "Viridis": [
        (68, 1, 84), (72, 40, 120), (62, 74, 137),
        (49, 104, 142), (38, 130, 142), (31, 158, 137),
        (53, 183, 121), (110, 206, 88), (181, 222, 43), (253, 231, 37),
    ],
    "Blues": [
        (247, 251, 255), (222, 235, 247), (198, 219, 239),
        (158, 202, 225), (107, 174, 214), (66, 146, 198),
        (33, 113, 181), (8, 81, 156), (8, 48, 107),
    ],
    "RdBu": [
        (5, 48, 97), (33, 102, 172), (67, 147, 195),
        (146, 197, 222), (209, 229, 240), (253, 219, 199),
        (244, 165, 130), (214, 96, 77), (178, 24, 43), (103, 0, 31),
    ],
    "RdYlGn": [
        (165, 0, 38), (215, 48, 39), (244, 109, 67),
        (253, 174, 97), (254, 224, 139), (217, 239, 139),
        (166, 217, 106), (102, 189, 99), (26, 152, 80), (0, 104, 55),
    ],
    "Spectral": [
        (158, 1, 66), (213, 62, 79), (244, 109, 67),
        (253, 174, 97), (254, 224, 139), (230, 245, 152),
        (171, 221, 164), (102, 194, 165), (50, 136, 189), (94, 79, 162),
    ],
}

CATEGORICAL_COLORS = [
    (31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40),
    (148, 103, 189), (140, 86, 75), (227, 119, 194), (127, 127, 127),
    (188, 189, 34), (23, 190, 207), (57, 59, 121), (99, 121, 57),
    (140, 109, 49), (132, 60, 57), (123, 65, 115), (49, 130, 189),
    (230, 85, 13), (49, 163, 84), (117, 107, 177), (99, 99, 99),
]

MISSING_RGBA = (180, 180, 180, 80)


def recommended_style(
    column: str,
    unit: str = "",
    kind: str = "continuous",
) -> dict[str, str]:
    """Return appropriate palette and directional legend caption for a layer."""
    col = (column or "").lower()
    u = (unit or "").lower()

    if kind == "categorical":
        return {
            "palette": "Categorical",
            "direction": "Dominant category / latent pattern",
        }

    # Uncertainty / dispersion
    if "uq_std" in col or col.endswith("__uq"):
        return {
            "palette": "Viridis",
            "direction": "Purple = low · Yellow = high 3-seed uncertainty (sd)",
        }

    # Protective Adaptive Capacity (+ = better protection)
    if (
        col.endswith("ac_score")
        or col.endswith("ac_sae")
        or "tree_cover" in col
        or "green_presence" in col
        or "flaechejebew" in col
        or "eigentuemerquote" in col
        or "waermepumpen" in col
    ):
        return {
            "palette": "RdYlGn",
            "direction": "Red = lower · Green = higher protection (+ = better)",
        }

    # Heavy rain / precipitation hazards & rain risk
    if any(k in col for k in (
        "risk_rain", "haz_rain", "__r10mm", "__r20mm",
        "__r95ptot", "__rx1day", "__rx5day", "water_presence",
    )):
        return {
            "palette": "Blues",
            "direction": "Light → Dark blue = higher rain hazard / risk",
        }

    # Centered z-score CVI / pillar / heat-hazard indices
    if u == "z" or any(col.endswith(s) for s in (
        "cvi_vuln", "cvi_vuln_pca", "exp_score", "exp_sae",
        "sen_score", "sen_sae", "haz_heat",
    )):
        return {
            "palette": "RdBu",
            "direction": "Blue = below avg (<0) · Red = above avg (>0) [z]",
        }

    # Heat risk, vulnerability percentiles, HYRAS heat, LST, imperviousness
    return {
        "palette": "YlOrRd",
        "direction": "Yellow → Dark red = low → high intensity",
    }


def compute_breaks(
    values: Sequence[float],
    mode: str = "quantile",
    n: int = 7,
    clip_pct: tuple[float, float] = (2.0, 98.0),
    log_scale: bool = False,
) -> list[float]:
    """Return ascending break points (n+1 edges for n classes)."""
    arr = np.asarray(values, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return [0.0, 1.0]
    lo, hi = np.nanpercentile(arr, list(clip_pct))
    if not np.isfinite(lo) or not np.isfinite(hi) or lo == hi:
        lo, hi = float(np.nanmin(arr)), float(np.nanmax(arr))
        if lo == hi:
            return [lo - 0.5, lo + 0.5]
    clipped = arr[(arr >= lo) & (arr <= hi)]
    if clipped.size == 0:
        clipped = arr

    work = clipped
    if log_scale:
        if np.nanmin(work) <= 0:
            work = work[work > 0]
            if work.size == 0:
                log_scale = False
                work = clipped
        if log_scale:
            work = np.log1p(work)

    if mode == "quantile":
        qs = np.linspace(0, 100, n + 1)
        breaks = np.unique(np.nanpercentile(work, qs))
        if breaks.size < 2:
            breaks = np.array([float(work.min()), float(work.max())])
    else:
        breaks = np.linspace(float(work.min()), float(work.max()), n + 1)

    if log_scale:
        breaks = np.expm1(breaks)
    return [float(b) for b in breaks]


def value_to_rgba(
    value: float | None,
    breaks: list[float],
    palette: str = "YlOrRd",
    alpha: int = 180,
) -> list[int]:
    colors = PALETTES.get(palette, PALETTES["YlOrRd"])
    if value is None or not np.isfinite(value):
        return list(MISSING_RGBA)
    # Map into n-1 colour bins from n break edges
    n_bins = max(len(breaks) - 1, 1)
    # Sample palette at bin centres
    idxs = np.linspace(0, len(colors) - 1, n_bins).astype(int)
    bin_i = int(np.searchsorted(breaks, value, side="right") - 1)
    bin_i = max(0, min(n_bins - 1, bin_i))
    r, g, b = colors[idxs[bin_i]]
    return [int(r), int(g), int(b), int(alpha)]


def colorize_series(
    series: pd.Series,
    breaks: list[float],
    palette: str = "YlOrRd",
    alpha: int = 180,
) -> list[list[int]]:
    return [
        value_to_rgba(
            float(v) if pd.notna(v) else None,
            breaks, palette, alpha,
        )
        for v in series
    ]


def legend_rows(
    breaks: list[float],
    palette: str = "YlOrRd",
    has_missing: bool = False,
) -> list[dict[str, Any]]:
    colors = PALETTES.get(palette, PALETTES["YlOrRd"])
    n_bins = max(len(breaks) - 1, 1)
    idxs = np.linspace(0, len(colors) - 1, n_bins).astype(int)
    rows = []
    for i in range(n_bins):
        r, g, b = colors[idxs[i]]
        lo, hi = breaks[i], breaks[i + 1]
        rows.append({
            "color": f"rgb({r},{g},{b})",
            "label": f"{lo:.3g} – {hi:.3g}",
        })
    if has_missing:
        r, g, b, _ = MISSING_RGBA
        rows.append({"color": f"rgb({r},{g},{b})", "label": "No data"})
    return rows


def colorize_categorical(
    series: pd.Series,
    alpha: int = 185,
) -> tuple[list[list[int]], list[dict[str, Any]]]:
    """Assign deterministic distinct RGBA colours + legend rows for categorical series."""
    vc = series.dropna().astype(str).value_counts()
    cats = list(vc.index[: len(CATEGORICAL_COLORS)])
    cmap = {
        cat: [*CATEGORICAL_COLORS[i % len(CATEGORICAL_COLORS)], int(alpha)]
        for i, cat in enumerate(cats)
    }
    fallback = [145, 145, 145, int(alpha)]
    colors: list[list[int]] = []
    has_missing = False
    has_other = False
    for v in series:
        if pd.isna(v):
            colors.append(list(MISSING_RGBA))
            has_missing = True
        else:
            sv = str(v)
            if sv in cmap:
                colors.append(cmap[sv])
            else:
                colors.append(fallback)
                has_other = True

    legend = []
    for cat in cats:
        r, g, b, _ = cmap[cat]
        legend.append({"color": f"rgb({r},{g},{b})", "label": cat})
    if has_other:
        legend.append({"color": "rgb(145,145,145)", "label": "Other"})
    if has_missing:
        r, g, b, _ = MISSING_RGBA
        legend.append({"color": f"rgb({r},{g},{b})", "label": "No data"})
    return colors, legend


def make_geojson_layer(
    geojson: dict,
    value_col: str = "value",
    pickable: bool = True,
) -> pdk.Layer:
    return pdk.Layer(
        "GeoJsonLayer",
        data=geojson,
        opacity=0.75,
        stroked=True,
        filled=True,
        get_fill_color="properties.fill_color",
        get_line_color=[80, 80, 80, 160],
        line_width_min_pixels=0.5,
        pickable=pickable,
        auto_highlight=True,
    )


def make_grid_cell_layer(
    df: pd.DataFrame,
    cell_size: float = 100.0,
    elevation_scale: float = 0.0,
) -> pdk.Layer:
    """GridCellLayer at lon/lat centres. cell_size in metres (approx)."""
    return pdk.Layer(
        "GridCellLayer",
        data=df,
        get_position=["lon", "lat"],
        get_fill_color="fill_color",
        get_elevation=elevation_scale,
        cell_size=cell_size,
        elevation_scale=1,
        extruded=False,
        pickable=True,
        auto_highlight=True,
        opacity=0.85,
    )


def make_view(
    lon: float = 10.4,
    lat: float = 51.2,
    zoom: float = 5.5,
    pitch: float = 0,
) -> pdk.ViewState:
    return pdk.ViewState(
        longitude=lon,
        latitude=lat,
        zoom=zoom,
        pitch=pitch,
        bearing=0,
    )


def bounds_center(df: pd.DataFrame) -> tuple[float, float, float]:
    """Return (lon, lat, zoom) fitting lon/lat columns."""
    if df.empty or "lon" not in df.columns:
        return 10.4, 51.2, 5.5
    lon0, lon1 = float(df["lon"].min()), float(df["lon"].max())
    lat0, lat1 = float(df["lat"].min()), float(df["lat"].max())
    lon_c = 0.5 * (lon0 + lon1)
    lat_c = 0.5 * (lat0 + lat1)
    span = max(lon1 - lon0, lat1 - lat0, 0.05)
    # rough zoom from span
    if span > 8:
        zoom = 5.5
    elif span > 3:
        zoom = 7.0
    elif span > 1:
        zoom = 8.5
    elif span > 0.3:
        zoom = 10.0
    else:
        zoom = 11.5
    return lon_c, lat_c, zoom
