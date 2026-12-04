"""Plotly chart builders styled for FundScope's editorial UI."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TEAL_PRIMARY = "#0D9488"
TEAL_DARK = "#0F766E"
SLATE_TEXT = "#0F172A"
SLATE_MUTED = "#475569"
GRID_COLOR = "#E2E8F0"


def _apply_editorial_layout(fig: go.Figure, title: str, height: int = 340) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=15, color=SLATE_TEXT), x=0.0, xanchor="left"),
        height=height,
        margin=dict(l=16, r=16, t=48, b=24),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#FFFFFF",
        font=dict(color=SLATE_TEXT, size=12),
        hoverlabel=dict(bgcolor="#0F172A", font_color="#FFFFFF"),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID_COLOR, tickfont=dict(color=SLATE_MUTED))
    fig.update_yaxes(gridcolor=GRID_COLOR, zerolinecolor=GRID_COLOR, tickfont=dict(color=SLATE_MUTED))
    return fig


def create_publications_by_year_chart(df: pd.DataFrame) -> go.Figure:
    """Create a Plotly bar chart of publications by year in the returned sample."""
    fig = px.bar(
        df,
        x="year",
        y="publications",
        hover_data={"year": True, "publications": True, "citations": True},
        labels={"year": "Publication Year", "publications": "Sampled Publications", "citations": "Total Citations"},
        color_discrete_sequence=[TEAL_PRIMARY],
    )
    fig.update_traces(marker_line_width=0, opacity=0.92)
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(dtick=1)
    return _apply_editorial_layout(fig, "Sampled Publications by Year")


def create_top_topics_chart(df: pd.DataFrame) -> go.Figure:
    """Create a horizontal bar chart of primary topics in the returned works."""
    ordered = df.sort_values("publications", ascending=True)
    fig = px.bar(
        ordered,
        x="publications",
        y="topic",
        orientation="h",
        labels={"publications": "Sampled Publications", "topic": ""},
        color_discrete_sequence=[TEAL_DARK],
    )
    fig.update_traces(marker_line_width=0)
    fig.update_xaxes(dtick=1)
    return _apply_editorial_layout(fig, "Top Research Topics in Sampled Works", height=360)


def create_top_funders_chart(df: pd.DataFrame) -> go.Figure:
    """Create a horizontal bar chart of most frequent funders in returned awards."""
    ordered = df.sort_values("awards", ascending=True)
    fig = px.bar(
        ordered,
        x="awards",
        y="funder",
        orientation="h",
        labels={"awards": "Recorded Awards in Sample", "funder": ""},
        color_discrete_sequence=["#1E293B"],
    )
    fig.update_traces(marker_line_width=0)
    fig.update_xaxes(dtick=1)
    return _apply_editorial_layout(fig, "Most Frequent Funders in Recorded Award Sample", height=360)


def create_topic_comparison_chart(df: pd.DataFrame) -> go.Figure:
    """Create a grouped bar chart comparing sampled publication years for two topics."""
    fig = px.bar(
        df,
        x="year",
        y="publications",
        color="topic",
        barmode="group",
        labels={"year": "Publication Year", "publications": "Sampled Publications", "topic": "Research Topic"},
        color_discrete_sequence=[TEAL_PRIMARY, "#334155"],
    )
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(dtick=1)
    fig.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    return _apply_editorial_layout(fig, "Sampled Publication Year Comparison")
