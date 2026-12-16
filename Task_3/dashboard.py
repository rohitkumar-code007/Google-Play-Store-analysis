
import json
from datetime import datetime, timedelta, timezone
from math import cos, pi, sin
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).with_name("radar_data.json")
IST = timezone(timedelta(hours=5, minutes=30))
APP_TYPES = ["Free", "Paid"]
COLORS = ["#087f86", "#ae4c1c"]


def radar_chart(metric_names, groups): 
    angles = [pi / 2 - index * 2 * pi / len(metric_names)
              for index in range(len(metric_names))]
    axes = pd.DataFrame({
        "Metric": metric_names,
        "x": [cos(angle) for angle in angles],
        "y": [sin(angle) for angle in angles],
    })
    rings = []
    for level in (25, 50, 75, 100):
        for position, angle in enumerate(angles + angles[:1]):
            rings.append({"Level": level, "Order": position,
                          "x": level * cos(angle), "y": level * sin(angle)})

    points = []
    for app_type, stats in groups.items():
        scores = stats["scores"]
        for position, (metric, score, angle) in enumerate(zip(
            metric_names + metric_names[:1], scores + scores[:1], angles + angles[:1]
        )):
            if score is not None:
                points.append({
                    "App type": app_type, "Metric": metric, "Percentile": score,
                    "Order": position, "x": score * cos(angle), "y": score * sin(angle),
                })

    x = alt.X("x:Q", axis=None, scale=alt.Scale(domain=[-145, 145]))
    y = alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[-125, 125]))
    grid = alt.Chart(pd.DataFrame(rings)).mark_line(color="#a4b4bd").encode(
        x=x, y=y, detail="Level:N", order="Order:Q"
    )
    spokes = alt.Chart(axes.assign(x2=100 * axes.x, y2=100 * axes.y,
                                   x=0, y=0)).mark_rule(color="#a4b4bd").encode(
        x=x, y=y, x2="x2:Q", y2="y2:Q"
    )
    labels = alt.Chart(axes.assign(x=118 * axes.x, y=112 * axes.y)).mark_text(
        fontSize=12, fontWeight="bold"
    ).encode(x=x, y=y, text="Metric:N")
    chart_points = pd.DataFrame(
        points, columns=["App type", "Metric", "Percentile", "Order", "x", "y"]
    )
    color = alt.Color("App type:N", scale=alt.Scale(domain=APP_TYPES, range=COLORS))
    complete_types = [kind for kind, stats in groups.items() if None not in stats["scores"]]
    lines = alt.Chart(chart_points[chart_points["App type"].isin(complete_types)]).mark_line(
        strokeWidth=3
    ).encode(x=x, y=y, color=color, order="Order:Q")
    markers = alt.Chart(chart_points).mark_circle(size=65).encode(
        x=x, y=y, color=color,
        tooltip=["App type:N", "Metric:N", alt.Tooltip("Percentile:Q", format=".2f")],
    )
    return (grid + spokes + lines + markers + labels).properties(
        width=560, height=480
    ).configure_view(stroke=None)


@st.fragment(run_every="1s")
def show_dashboard():
    if datetime.now(IST).hour != 13:
        st.info("The radar chart is available from 1:00 to 2:00 PM IST.")
        return

    try:
        dashboard_data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st.error("Run code.ipynb to generate radar_data.json, then reopen the dashboard.")
        return

    views = dashboard_data["views"]
    metric_names = dashboard_data["metrics"]
    category = st.selectbox("Category", list(views),
                            format_func=lambda name: name.replace("_", " ").title())
    groups = views[category]
    composite_scores = {}
    table = {"Metric": metric_names}

    for app_type, column in zip(APP_TYPES, st.columns(2)):
        stats = groups.get(app_type)
        table[f"{app_type} value"] = stats["raw"] if stats else [None] * len(metric_names)
        table[f"{app_type} percentile"] = stats["scores"] if stats else [None] * len(metric_names)
        performance = [score for name, score in zip(metric_names, table[f"{app_type} percentile"])
                       if name != "Average size"]
        if stats and None not in performance:
            score = sum(performance) / len(performance)
            composite_scores[app_type] = score
            column.metric(f"{app_type} apps", f"{score:.2f}/100", f'{stats["count"]} records',
                          delta_color="off")
        else:
            detail = "Score unavailable" if stats else "No qualifying records"
            column.metric(f"{app_type} apps", detail)

    if len(composite_scores) == 2:
        difference = composite_scores["Free"] - composite_scores["Paid"]
        if abs(difference) < 1e-9:
            st.info("Composite scores are tied.")
        else:
            winner = "Free" if difference > 0 else "Paid"
            st.success(f"Higher composite score: {winner} apps")
    else:
        st.info("A composite comparison is unavailable for this view.")

    st.altair_chart(radar_chart(metric_names, groups), width="content")
    st.dataframe(pd.DataFrame(table), hide_index=True)
    st.caption("Radar axes show percentiles from 0 to 100. The composite averages five "
               "percentiles and excludes average size. Revenue estimates upfront purchases.")


st.set_page_config(page_title="Play Store app comparison", layout="centered")
st.title("Play Store app comparison")
show_dashboard()
