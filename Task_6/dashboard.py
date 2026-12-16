from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "Filteredplaystoreddata.csv"

def select_apps(data):
    valid_mask = (
        data["Category"].str.upper().str.startswith(("T", "P", "B"), na=False)
        & data["Rating"].ge(4.2)
        & data["Reviews"].gt(1000)
        & data["Size"].between(20, 80)
        & data["Installs"].ge(10000)
        & data["App"].str.strip().ne("")
        & ~data["App"].str.contains(r"\d", na=True)
    )
    eligible = data.loc[valid_mask].copy()
    eligible["Last Updated"] = pd.to_datetime(eligible["Last Updated"], errors="raise")
    assert eligible["Last Updated"].notna().all()
    apps = (
        eligible.sort_values("Last Updated", kind="stable")
        .drop_duplicates("App", keep="last")
        .copy()
    )
    apps["Month"] = apps["Last Updated"].dt.to_period("M")

    return apps


def monthly_totals(apps):
    # Each app contributes its reported install threshold to its last-update month.
    months = pd.period_range(apps["Month"].min(), apps["Month"].max(), freq="M")
    timeline = pd.MultiIndex.from_product(
        [sorted(apps["Category"].unique()), months], names=["Category", "Month"]
    )
    monthly = (
        apps.groupby(["Category", "Month"])["Installs"].sum()
        .reindex(timeline, fill_value=0)
        .rename("Monthly install threshold total")
        .reset_index()
    )
    monthly["Cumulative install threshold total"] = monthly.groupby("Category")[
        "Monthly install threshold total"
    ].cumsum()

    return monthly


def calculate_growth(monthly):
    monthly = monthly.copy()
    # Compare each category with its previous calendar month.
    previous = monthly.groupby("Category")["Monthly install threshold total"].shift()
    current = monthly["Monthly install threshold total"]
    monthly["Growth (%)"] = (current - previous).div(previous.where(previous > 0)).mul(100)

    # Compare current growth with prior months in the same category.
    history = monthly.groupby("Category")["Growth (%)"]
    def prior_window(values):
        return values.shift().rolling(12, min_periods=3)

    mean_growth = history.transform(lambda values: prior_window(values).mean())
    std_growth = history.transform(lambda values: prior_window(values).std())
    monthly["Rolling Z"] = (monthly["Growth (%)"] - mean_growth).div(std_growth.where(std_growth > 0))
    monthly["Anomaly"] = monthly["Growth (%)"].gt(25) & monthly["Rolling Z"].gt(2)
    monthly["Assessment"] = "Within thresholds"
    monthly.loc[mean_growth.isna(), "Assessment"] = "Insufficient history"
    monthly.loc[std_growth.eq(0), "Assessment"] = "No historical variation"
    monthly.loc[monthly["Growth (%)"].isna(), "Assessment"] = "Growth undefined"
    monthly.loc[monthly["Anomaly"], "Assessment"] = "Unusual increase"
    return monthly


labels = {
    "TRAVEL_AND_LOCAL": "Voyages et infos locales",
    "PRODUCTIVITY": "Productividad",
    "PHOTOGRAPHY": "写真",
}
colors = ["#a33c70", "#805333", "#407b36", "#95611e", "#6556a4",
          "#23799c", "#aa492c", "#157865", "#435e9e"]
metrics = ["Monthly install threshold total", "Cumulative install threshold total", "Growth (%)"]

def build_chart(monthly, metric):
    categories = sorted(monthly["Category"].unique())
    figure = go.Figure()
    growth_view = metric == "Growth (%)"
    # Center the stacked bands around zero at each month.
    lower = -monthly.groupby("Month")[metric].sum() / 2
    for category, color in zip(categories, colors):
        frame = monthly.loc[monthly["Category"].eq(category)].set_index("Month")
        name = labels.get(category, category.replace("_", " ").title())
        x = frame.index.astype(str).tolist()
        values = frame[metric]
        if growth_view:
            middle = values
        else:
            upper = lower + values
            middle = (lower + upper) / 2
            figure.add_scatter(x=x + x[::-1], y=list(upper) + list(lower[::-1]),
                               mode="lines", line=dict(width=0), fill="toself",
                               fillcolor=color, opacity=0.52, hoverinfo="skip",
                               legendgroup=category, showlegend=False)
            lower = upper

        figure.add_scatter(
            x=x, y=middle.tolist(), name=name, legendgroup=category,
            mode="lines+markers" if growth_view else "markers",
            line=dict(color=color), marker=dict(color=color, size=5, opacity=1 if growth_view else 0.45),
            customdata=list(zip(values, frame["Assessment"])),
            hovertemplate=("%{x}<br>" + metric + ": %{customdata[0]:,.1f}<br>%{customdata[1]}"),
            connectgaps=False,
        )
        for month in frame.index[frame["Anomaly"]]:
            point = middle.loc[month]
            figure.add_scatter(x=[str(month)], y=[point], mode="markers", legendgroup=category,
                               marker=dict(size=14, color=color, line=dict(width=2,color="white")),
                               showlegend=False, name=name, hoverinfo="name")
            figure.add_annotation(x=str(month), y=point, ax=-75, ay=-48, arrowcolor=color,
                                  bgcolor="white", bordercolor=color, text=f"{name} +{frame.at[month, 'Growth (%)']:.0f}%"
                                  + f"<br>Z = {frame.at[month, 'Rolling Z']:.2f}")
    figure.update_layout(template="plotly_white", height=620, margin=dict(t=75,b=90),
                         title=metric + " by last-update month", hovermode="closest",
                         legend=dict(orientation="h",itemclick=False,itemdoubleclick=False),
                         xaxis=dict(type="date", title="Last-update month"),
                         yaxis=dict(title="Growth (%)" if growth_view else None,
                                    showticklabels=growth_view, showgrid=growth_view, zeroline=growth_view))
    return figure


IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def in_display_window(now):
    return 16 <= now.astimezone(IST).hour < 18


@st.cache_data
def load_monthly(path, modified_at):
    apps = select_apps(pd.read_csv(path))
    return calculate_growth(monthly_totals(apps))


@st.fragment(run_every="1s")
def dashboard():
    if not in_display_window(datetime.now(IST)):
        return

    monthly = load_monthly(DATA_PATH, DATA_PATH.stat().st_mtime_ns)
    st.title("Play Store install trends")
    st.caption("Each app's reported install threshold is counted once in its last-update month.")
    metric = st.radio("View", metrics, horizontal=True)
    st.plotly_chart(build_chart(monthly, metric), width="stretch", key="install-trends")
    st.caption("Highlighted months exceed 25% growth and a rolling Z-score of 2.")

if __name__ == "__main__":
    st.set_page_config(page_title="Play Store install trends", layout="wide")
    dashboard()
