from datetime import datetime, timedelta, timezone
from math import cos, pi, sin, sqrt
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
CATEGORIES = {name: name.title() for name in
              "GAME BEAUTY BUSINESS COMICS COMMUNICATION DATING ENTERTAINMENT SOCIAL EVENTS".split()}
CATEGORIES.update(BEAUTY="सुंदरता", BUSINESS="வணிகம்", DATING="Partnersuche")
SIZE_RADIUS = 3.2
RATING_RADIUS = 0.055


@st.cache_data
def load_apps():
    columns = ["App", "Category", "Rating", "Reviews", "Size", "Installs", "Last Updated"]
    apps = pd.read_csv(ROOT / "Filteredplaystoreddata.csv", usecols=columns)
    reviews = pd.read_csv(ROOT / "User Reviews.csv", usecols=["App", "Sentiment_Subjectivity"])
    subjectivity = reviews.groupby("App").Sentiment_Subjectivity.mean()
    apps = apps[apps.Category.isin(CATEGORIES) & ~apps.App.str.contains("s", case=False, na=True)].copy()

    apps = apps.sort_values(["Last Updated", "Reviews"], ascending=False, kind="stable").drop_duplicates("App")
    apps["Subjectivity"] = apps.App.map(subjectivity)
    apps = apps[apps.Rating.gt(3.5) & apps.Reviews.gt(500) & apps.Installs.gt(50000)
                & apps.Size.between(10, 100) & apps.Subjectivity.gt(0.5)].copy()
    apps["Category"] = apps.Category.map(CATEGORIES)
    flags = {}
    for metric in ["Size", "Rating"]:
        groups = apps.groupby("Category")[metric]
        q1 = groups.transform("quantile", q=0.25)
        q3 = groups.transform("quantile", q=0.75)
        margin = 1.5 * (q3 - q1)
        flags[metric] = ~apps[metric].between(q1 - margin, q3 + margin)
    apps["Outlier"] = [", ".join(metric for metric in flags if flags[metric].at[i]) for i in apps.index]
    return apps


def hex_cell(size, rating):

    x, y = (size - 10) / SIZE_RADIUS, (rating - 3.5) / RATING_RADIUS
    q, r = x / sqrt(3) - y / 3, 2 * y / 3
    s = -q - r
    a, b, c = round(q), round(r), round(s)
    errors = [abs(a - q), abs(b - r), abs(c - s)]
    if max(errors) == errors[0]:
        a = -b - c
    elif max(errors) == errors[1]:
        b = -a - c
    return a, b


def hexagons(apps):
    cells = apps.assign(cell=[hex_cell(s, r) for s, r in zip(apps.Size, apps.Rating)])
    vertices = []
    for (q, r), group in cells.groupby("cell"):
        cx = 10 + sqrt(3) * SIZE_RADIUS * (q + r / 2)
        cy = 3.5 + 1.5 * RATING_RADIUS * r
        for corner in range(7):
            angle = pi * (corner / 3 + 1 / 6)
            vertices.append(dict(x=cx + SIZE_RADIUS * cos(angle), y=cy + RATING_RADIUS * sin(angle),
                                 cell=f"{q},{r}", corner=corner, Apps=len(group),
                                 Mean=group.Installs.mean(), Titles=", ".join(sorted(group.App))))
    return pd.DataFrame(vertices)


def make_chart(apps):
    xs = alt.Scale(domain=[5, 106], nice=False)
    ys = alt.Scale(domain=[3.4, 5.1], nice=False)
    bins = alt.Chart(hexagons(apps)).mark_line(stroke="white", strokeWidth=1).encode(
        x=alt.X("x:Q", title="App size (MB)", scale=xs),
        y=alt.Y("y:Q", title="Rating", scale=ys),
        detail="cell:N", order="corner:O",
        fill=alt.Fill("Mean:Q", title="Mean installs", scale=alt.Scale(scheme="tealblues", zero=True),
                      legend=alt.Legend(format="~s", orient="bottom")),
        tooltip=["Apps:Q", alt.Tooltip("Mean:Q", title="Mean installs", format=",.0f"), "Titles:N"])
    base = alt.Chart(apps).encode(x=alt.X("Size:Q", scale=xs), y=alt.Y("Rating:Q", scale=ys),
                                  tooltip=["App:N", "Category:N", "Size:Q", "Rating:Q",
                                           alt.Tooltip("Installs:Q", format=","), "Outlier:N"])
    games = base.transform_filter(alt.datum.Category == "Game").mark_circle(
        color="#ff69b4", size=85, stroke="#65334d")
    outliers = base.transform_filter(alt.datum.Outlier != "")
    points = outliers.mark_point(shape="diamond", size=155, color="#cc6500", strokeWidth=2)
    labels = outliers.mark_text(align="left", dx=8, dy=-9).encode(text="App:N")
    main = (bins + games + points + labels).properties(width=540, height=350)
    size_hist = alt.Chart(apps).mark_bar(color="#608d99").encode(
        x=alt.X("Size:Q", bin=alt.Bin(step=5), scale=xs, axis=None),
        y=alt.Y("count():Q", title="Apps", axis=alt.Axis(tickMinStep=1)),
        tooltip=[alt.Tooltip("Size:Q", bin=alt.Bin(step=5)), "count():Q"]).properties(width=540, height=65)
    rating_hist = alt.Chart(apps).mark_bar(color="#608d99").encode(
        y=alt.Y("Rating:Q", bin=alt.Bin(step=0.1), scale=ys, axis=None),
        x=alt.X("count():Q", title="Apps", axis=alt.Axis(tickMinStep=1)),
        tooltip=[alt.Tooltip("Rating:Q", bin=alt.Bin(step=0.1)), "count():Q"]).properties(width=95, height=350)
    return alt.vconcat(size_hist, alt.hconcat(main, rating_hist, spacing=6), spacing=6
                       ).configure_view(stroke=None)


def is_visible(now):
    return 17 <= now.astimezone(IST).hour < 19


@st.fragment(run_every="1s")
def dashboard():
    if not is_visible(datetime.now(IST)):
        st.info("The chart is available daily from 5:00 PM until 7:00 PM IST.")
        return
    apps = load_apps()
    category = st.selectbox("Category", ["All categories", *CATEGORIES.values()])
    if category != "All categories":
        apps = apps[apps.Category == category]
    if apps.empty:
        st.info("No apps meet the filters for this selection.")
        return
    st.caption(f"{len(apps)} qualifying apps · Pink circles mark Game apps · Diamonds mark category outliers")
    st.altair_chart(make_chart(apps), width="content")


if __name__ == "__main__":
    st.set_page_config(page_title="App size and rating", layout="wide")
    st.title("App size and rating")
    dashboard()
