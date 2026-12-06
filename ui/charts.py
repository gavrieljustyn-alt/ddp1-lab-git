"""Visualisasi Plotly bergaya terang & glass card (maksimal 1 grafik per tab fitur, bebas tumpang tindih)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import plotly.graph_objects as go
from plotly.subplots import make_subplots


def _apply_glass_layout(fig: go.Figure, title: str, height: int = 410) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Plus Jakarta Sans, sans-serif", size=15, color="#0F172A"),
            x=0.01,
            y=0.96,
            yanchor="top",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.38)",
        font=dict(family="DM Sans, sans-serif", color="#64748B", size=12),
        height=height,
        margin=dict(l=56, r=56, t=64, b=88),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.24,
            xanchor="center",
            x=0.5,
            font=dict(color="#0F172A", size=12),
        ),
        hoverlabel=dict(
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor="#CBD5E1",
            font=dict(color="#0F172A", family="DM Sans, sans-serif"),
        ),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor="#E2E8F0",
        zeroline=False,
        linecolor="#CBD5E1",
        tickfont=dict(color="#64748B"),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="#E2E8F0",
        zeroline=False,
        linecolor="#CBD5E1",
        tickfont=dict(color="#64748B"),
    )
    return fig


def build_grade_threshold_chart(
    grade_scale: List[Dict[str, Any]],
    projected_score: Optional[float],
    target_grade: str,
) -> Optional[go.Figure]:
    """1 Grafik Tab Prediksi Nilai Akhir: Posisi nilai proyeksi terhadap ambang batas huruf mutu."""
    if projected_score is None:
        return None

    ordered = sorted(grade_scale, key=lambda item: float(item["min_nilai"]))
    letters = [str(item["huruf"]) for item in ordered]
    thresholds = [float(item["min_nilai"]) for item in ordered]
    target_row = next((r for r in ordered if str(r["huruf"]).upper() == target_grade.upper()), None)

    bar_colors = [
        "#3B82F6" if str(item["huruf"]).upper() == target_grade.upper() else "#BAE6FD"
        for item in ordered
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=letters,
            y=thresholds,
            name="Batas Huruf Mutu",
            marker=dict(color=bar_colors, line=dict(color="#4F86F7", width=1)),
            hovertemplate="Huruf %{x}<br>Batas Minimal: %{y:.1f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=letters,
            y=[projected_score] * len(letters),
            name=f"Nilai Proyeksi ({projected_score:.2f})",
            mode="lines",
            line=dict(color="#0F172A", width=2.5),
            hovertemplate=f"Nilai Proyeksi: {projected_score:.2f}<extra></extra>",
        )
    )
    if target_row is not None:
        target_val = float(target_row["min_nilai"])
        fig.add_trace(
            go.Scatter(
                x=letters,
                y=[target_val] * len(letters),
                name=f"Target {target_grade} ({target_val:.0f})",
                mode="lines",
                line=dict(color="#818CF8", width=2, dash="dot"),
                hovertemplate=f"Target {target_grade}: {target_val:.0f}<extra></extra>",
            )
        )

    fig.update_yaxes(range=[0, 108], title_text="Skor (0–100)")
    fig.update_xaxes(title_text="Skala Huruf Mutu")
    return _apply_glass_layout(fig, "Posisi Nilai Proyeksi terhadap Ambang Huruf Mutu")


def build_graduation_projection_chart(
    timeline: List[Dict[str, Any]],
    required_sks: int,
) -> Optional[go.Figure]:
    """1 Grafik Tab Perencana Kelulusan: Progres akumulasi SKS & tren proyeksi IPS/IPK."""
    if not timeline:
        return None

    labels = [str(item["label"]) for item in timeline]
    cum_sks = [item["akumulasi_sks"] for item in timeline]
    ips_vals = [item["ips"] for item in timeline]
    ipk_vals = [item["ipk_proyeksi"] for item in timeline]
    max_cum = max([required_sks, *cum_sks, 1])

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=labels,
            y=cum_sks,
            name="Akumulasi SKS",
            marker=dict(color="rgba(125, 211, 252, 0.72)", line=dict(color="#3B82F6", width=1.2)),
            hovertemplate="%{x}<br>Akumulasi SKS: %{y}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=[required_sks] * len(labels),
            name=f"Syarat Lulus ({required_sks} SKS)",
            mode="lines",
            line=dict(color="#0F172A", width=2, dash="dot"),
            hovertemplate=f"Syarat Lulus: {required_sks} SKS<extra></extra>",
        ),
        secondary_y=False,
    )

    if any(v is not None for v in ipk_vals):
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=ipk_vals,
                name="Proyeksi IPK",
                mode="lines+markers",
                line=dict(color="#3B82F6", width=3),
                marker=dict(size=8, color="#3B82F6"),
                hovertemplate="%{x}<br>Proyeksi IPK: %{y:.2f}<extra></extra>",
            ),
            secondary_y=True,
        )

    if any(v is not None for v in ips_vals):
        fig.add_trace(
            go.Scatter(
                x=labels,
                y=ips_vals,
                name="Target IPS",
                mode="lines+markers",
                line=dict(color="#818CF8", width=2, dash="dash"),
                marker=dict(size=7, color="#DDD6FE", line=dict(color="#818CF8", width=1.5)),
                hovertemplate="%{x}<br>Target IPS: %{y:.2f}<extra></extra>",
            ),
            secondary_y=True,
        )

    fig.update_yaxes(
        title_text="Akumulasi SKS",
        range=[0, int(max_cum * 1.16) + 1],
        secondary_y=False,
        showgrid=True,
        gridcolor="#E2E8F0",
    )
    fig.update_yaxes(title_text="IPS / IPK (0–4.00)", range=[0, 4.2], secondary_y=True, showgrid=False)
    return _apply_glass_layout(fig, "Progres Akumulasi SKS & Proyeksi IPS / IPK per Semester", height=420)


def _build_3d_prism_traces(
    grade_distribution: List[Dict[str, Any]],
    y_lane: int,
    value_key: str,
    color: str,
    series_name: str,
) -> tuple[go.Mesh3d, go.Scatter3d]:
    vx: List[float] = []
    vy: List[float] = []
    vz: List[float] = []
    ti: List[int] = []
    tj: List[int] = []
    tk: List[int] = []

    mx: List[float] = []
    my: List[float] = []
    mz: List[float] = []
    m_text: List[str] = []
    m_hover: List[str] = []

    half_w = 0.28
    half_d = 0.24
    tris = [
        (0, 1, 2), (0, 2, 3),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (1, 2, 6), (1, 6, 5),
        (2, 3, 7), (2, 7, 6),
        (3, 0, 4), (3, 4, 7),
    ]

    for idx, item in enumerate(grade_distribution):
        val = int(item.get(value_key) or 0)
        h = float(val) if val > 0 else 0.08
        base = len(vx)
        x0, x1 = idx - half_w, idx + half_w
        y0, y1 = y_lane - half_d, y_lane + half_d
        corners = [
            (x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0),
            (x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h),
        ]
        for cx, cy, cz in corners:
            vx.append(cx)
            vy.append(cy)
            vz.append(cz)
        for a, b, c in tris:
            ti.append(base + a)
            tj.append(base + b)
            tk.append(base + c)

        if val > 0:
            mx.append(float(idx))
            my.append(float(y_lane))
            mz.append(float(val) + 0.35)
            m_text.append(str(val))
            m_hover.append(f"Huruf {item['huruf']}<br>{series_name}: {val}")

    mesh = go.Mesh3d(
        x=vx,
        y=vy,
        z=vz,
        i=ti,
        j=tj,
        k=tk,
        color=color,
        opacity=0.92,
        flatshading=True,
        lighting=dict(ambient=0.65, diffuse=0.85, specular=0.45, roughness=0.35, fresnel=0.25),
        lightposition=dict(x=120, y=-150, z=220),
        name=series_name,
        showlegend=True,
        hoverinfo="skip",
    )
    markers = go.Scatter3d(
        x=mx,
        y=my,
        z=mz,
        mode="text+markers",
        text=m_text,
        textposition="top center",
        textfont=dict(family="JetBrains Mono, monospace", size=11, color="#0F172A"),
        marker=dict(size=4.5, color=color, line=dict(color="#FFFFFF", width=1)),
        hovertext=m_hover,
        hoverinfo="text",
        showlegend=False,
        name=series_name,
    )
    return mesh, markers


def build_course_distribution_chart(grade_distribution: List[Dict[str, Any]]) -> Optional[go.Figure]:
    """1 Grafik Tab Data Mata Kuliah: Grafik 3D interaktif distribusi jumlah MK & total SKS."""
    has_any = any((item.get("jumlah_mk") or 0) > 0 for item in grade_distribution)
    if not has_any:
        return None

    sks_mesh, sks_markers = _build_3d_prism_traces(grade_distribution, 0, "total_sks", "#3B82F6", "Total SKS")
    mk_mesh, mk_markers = _build_3d_prism_traces(grade_distribution, 1, "jumlah_mk", "#818CF8", "Jumlah Mata Kuliah")

    max_z = max(
        [1] + [max(int(d.get("total_sks") or 0), int(d.get("jumlah_mk") or 0)) for d in grade_distribution]
    )

    fig = go.Figure(data=[sks_mesh, mk_mesh, sks_markers, mk_markers])
    fig.update_layout(
        title=dict(
            text="Grafik 3D Distribusi SKS & Jumlah Mata Kuliah per Huruf Mutu",
            font=dict(family="Plus Jakarta Sans, sans-serif", size=15, color="#0F172A"),
            x=0.01,
            y=0.96,
            yanchor="top",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, sans-serif", color="#64748B", size=12),
        height=460,
        margin=dict(l=16, r=16, t=56, b=56),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.08,
            xanchor="center",
            x=0.5,
            font=dict(color="#0F172A", size=12),
        ),
        scene=dict(
            bgcolor="rgba(255,255,255,0.25)",
            aspectmode="manual",
            aspectratio=dict(x=1.75, y=0.78, z=0.92),
            camera=dict(eye=dict(x=1.52, y=-1.72, z=1.04)),
            xaxis=dict(
                title="Huruf Mutu",
                tickvals=list(range(len(grade_distribution))),
                ticktext=[str(d["huruf"]) for d in grade_distribution],
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.72)",
                gridcolor="#CBD5E1",
            ),
            yaxis=dict(
                title="Kategori",
                tickvals=[0, 1],
                ticktext=["Total SKS", "Jumlah MK"],
                range=[-0.6, 1.6],
                showbackground=True,
                backgroundcolor="rgba(241, 245, 249, 0.72)",
                gridcolor="#CBD5E1",
            ),
            zaxis=dict(
                title="Jumlah",
                range=[0, int(max_z * 1.25) + 1],
                showbackground=True,
                backgroundcolor="rgba(255, 255, 255, 0.82)",
                gridcolor="#CBD5E1",
            ),
        ),
    )
    return fig
