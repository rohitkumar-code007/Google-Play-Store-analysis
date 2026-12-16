import json
from calendar import month_abbr
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).with_name("heatmap_data.json")
IST = timezone(timedelta(hours=5, minutes=30))
MONTHS = list(month_abbr)[1:]


def calendar_chart(records):
    frame = pd.DataFrame(records)
    frame["month_name"] = frame["month"].map(dict(enumerate(MONTHS, start=1)))

    base = alt.Chart(frame).encode(
        x=alt.X("month_name:O", title=None, sort=MONTHS, scale=alt.Scale(domain=MONTHS)),
        y=alt.Y("year:O", title=None, sort="ascending"),
        tooltip=[
            alt.Tooltip("month_name:N", title="Month"),
            alt.Tooltip("year:O", title="Year"),
            alt.Tooltip("installs:Q", title="Installs", format=",.2f"),
            alt.Tooltip("growth:Q", title="MoM growth (%)", format=".2f"),
            alt.Tooltip("rolling:Q", title="3-month rolling average", format=",.2f"),
            alt.Tooltip("reviews:Q", title="Reviews", format=",.0f"),
            alt.Tooltip("status:N", title="Forecast status"),
        ],
    )
    cells = base.mark_rect(cornerRadius=3, stroke="white").encode(
        color=alt.condition(
            alt.datum.status == "Actual",
            alt.Color("installs:Q", title="Historical installs", scale=alt.Scale(scheme="blues")),
            alt.value("#e5e7eb"),
        ),
    )
    forecast = base.transform_filter(alt.datum.status == "Forecast").mark_rect(
        cornerRadius=3, color="#ddd6fe", stroke="#6d28d9", strokeDash=[4, 2], strokeWidth=2
    )
    growth = base.transform_filter(alt.datum.growth > 20).mark_rect(
        cornerRadius=3, fillOpacity=0, stroke="#c46200", strokeWidth=3
    )
    return (cells + forecast + growth).properties(height=alt.Step(37))


@st.fragment(run_every="1s")
def show_dashboard():
    if not time(18) <= datetime.now(IST).time() < time(21):
        return

    st.title("Play Store installs")
    if not DATA_PATH.exists():
        st.info("Run code.ipynb to prepare the dashboard data.")
        return

    sources = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    source_name = st.selectbox("Monthly source", list(sources), index=None)
    if source_name is None:
        return

    source = sources[source_name]
    st.caption(source["note"])
    categories = source["categories"]
    if not categories:
        st.info("No eligible categories have monthly observations.")
        return

    category = st.selectbox("Category", list(categories), key=f"category_{source_name}")
    st.altair_chart(calendar_chart(categories[category]), width="stretch")
    st.caption("Purple dashed cells show forecasts. Orange outlines mark growth above 20%.")


st.set_page_config(page_title="Play Store installs", layout="wide")
show_dashboard()
