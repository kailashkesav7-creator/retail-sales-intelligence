"""Helpers shared by all pages."""
import re

import pandas as pd
import plotly.express as px
import streamlit as st

px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = ["#1f6feb", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6", "#64748b"]
DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def fmt(x) -> str:
    a = abs(x)
    if a >= 1e9: return f"{x / 1e9:.2f}B"
    if a >= 1e6: return f"{x / 1e6:.2f}M"
    if a >= 1e3: return f"{x / 1e3:.1f}K"
    return f"{x:,.0f}"


def show(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=50, b=10), title_font_size=16)
    st.plotly_chart(fig, width="stretch")


def header(title, sub=""):
    st.title(title)
    if sub: st.caption(sub)


def natkey(s):  # sorts "2" before "10"
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", str(s))]


def national(D, s, e) -> pd.Series:
    d = D["daily_store"]
    return d[(d.date >= s) & (d.date <= e)].groupby("date")["sales"].sum()


def monthly_slice(D, s, e) -> pd.DataFrame:
    m = D["monthly"]
    return m[(m.month >= s.replace(day=1)) & (m.month <= e)]
