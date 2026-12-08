# small reusable bits: disclaimer, flag banner, charts
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.i18n import t

# english copy. the page itself shows t("disclaimer") so it follows the picked language
DISCLAIMER = (
    "ChronUCare helps you track and talk to your doctor. It does not diagnose. "
    "In an emergency, go to the nearest hospital."
)


def disclaimer():
    st.caption(t("disclaimer"))


def page_tabs(labels: list[str], key: str):
    """sub-tabs that stay on the open one across reruns (buttons, saves, deletes).
    to jump to a tab after an action: st.session_state[f"{key}_go"] = index, then st.rerun().
    labels may change (a count, another language) - the same position stays open."""
    # last run's labels, so if the label text changed we can still find the open tab by position
    old = st.session_state.get(f"{key}_labels") or []
    go_to = st.session_state.pop(f"{key}_go", None)
    if go_to is not None:
        st.session_state[key] = labels[go_to]
    elif st.session_state.get(key) not in labels:
        cur = st.session_state.get(key)
        st.session_state[key] = labels[old.index(cur)] if cur in old and old.index(cur) < len(labels) else labels[0]
    st.session_state[f"{key}_labels"] = labels
    return st.tabs(labels, key=key, on_change="rerun")


def flag_banner(flags: dict):
    # shown in the patient's language: the backend sends reason codes alongside the english text
    if "codes" in flags:
        message = t("flag_" + flags["level"])
        reasons = [t("r_" + c["code"], **{k: v for k, v in c.items() if k != "code"}) for c in flags["codes"]]
    else:
        message, reasons = flags["message"], flags.get("reasons", [])
    lines = "\n".join(f"- {r}" for r in reasons)
    body = f"**{message}**" + (f"\n\n{lines}" if lines else "")
    if flags["level"] == "urgent":
        st.error(body)
    elif flags["level"] == "soon":
        st.warning(body)
    else:
        st.success(body)


def trend_charts(entries: list[dict], key: str = ""):
    if not entries:
        st.info(t("t_no_entries"))
        return
    df = pd.DataFrame(entries)
    df["date"] = pd.to_datetime(df["date"])

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["date"], y=df["stool_count"], name=t("ch_stool"), mode="lines+markers"))
    fig.add_trace(go.Scatter(x=df["date"], y=df["pain"], name=t("ch_pain"), mode="lines+markers"))
    # red x on days with blood, drawn on the stool line
    blood = df[df["blood"] == 1]
    fig.add_trace(
        go.Scatter(
            x=blood["date"],
            y=blood["stool_count"],
            name=t("ch_blood"),
            mode="markers",
            marker=dict(size=14, symbol="x", color="#C0392B"),
        )
    )
    fig.update_layout(
        height=340, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=1.15), yaxis_title=t("ch_y")
    )
    st.plotly_chart(fig, width="stretch", key=f"trend_{key}")


def lab_chart(values: list[dict], meta: dict, title: str, key: str):
    """one lab test over time, with the usual range shaded"""
    df = pd.DataFrame(values)
    df["date"] = pd.to_datetime(df["date"])
    lo, hi = meta["low"], meta["high"]
    # some headroom so the value labels above the dots don't get cut off
    top = max(df["value"].max(), hi) * 1.15
    fig = go.Figure()
    # shaded band = usual range
    fig.add_hrect(y0=lo, y1=hi, fillcolor="#0F766E", opacity=0.08, line_width=0)
    # orange dots for values outside the range
    colors = ["#C2410C" if (v > hi or v < lo) else "#0F766E" for v in df["value"]]
    fig.add_trace(
        go.Scatter(
            x=df["date"],
            y=df["value"],
            mode="lines+markers+text",
            text=df["value"],
            textposition="top center",
            marker=dict(size=10, color=colors),
            line=dict(color="#94A3B8"),
            name=title,
            showlegend=False,
        )
    )
    first, last = df["date"].min(), df["date"].max()
    pad = max((last - first) * 0.1, pd.Timedelta(days=15))  # one value alone still gets a readable axis
    fig.update_layout(
        title=dict(text=f"{title} ({meta['unit']})", font=dict(size=14)),
        height=240,
        margin=dict(l=10, r=10, t=40, b=10),
        yaxis=dict(range=[0, top]),
        xaxis=dict(type="date", tickformat="%d %b %Y", range=[first - pad, last + pad], nticks=5),
    )
    st.plotly_chart(fig, width="stretch", key=f"lab_{key}")
    st.caption(t("t_usual", low=lo, high=hi, unit=meta["unit"]))
