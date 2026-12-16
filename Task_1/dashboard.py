#import required modules and libraries
import streamlit as st
from zoneinfo import ZoneInfo
from datetime import datetime, time
from streamlit_autorefresh import st_autorefresh
from pathlib import Path
import pandas as pd
 

st.set_page_config(
    page_title="Play Store Analytics",
    layout="wide"
)

st.title("Google Play Store Category Performance")
 
st_autorefresh(interval=30000, key="dashboard_refresh")

  

india_time = datetime.now(
    ZoneInfo("Asia/Kolkata")
).time()

start_time = time(15, 0)
end_time = time(17, 0)


if start_time <= india_time < end_time:

  

    metrics_path = Path(__file__).with_name("category_metrics.csv")
    heatmap_path = Path(__file__).with_name("clustered_heatmap.html")

    numeric_columns = ["Total_Installs", "Total_Reviews", "Composite_Score"]
    required_columns = ["Category", *numeric_columns]

    try:
        df = pd.read_csv(metrics_path, usecols=required_columns)
        if df.empty or df["Category"].isna().any():
            raise ValueError("csv is empty")

        for column in numeric_columns:
            df[column] = pd.to_numeric(df[column], errors="raise")
            if df[column].isna().any() or df[column].isin([float("inf"), float("-inf")]).any():
                raise ValueError(f"{column} must contain finite numbers.")
    except FileNotFoundError:
        st.error("File not found") 
    
    except (OSError, ValueError) as error:
        st.error(f" Error reading metric: {error}")
    else: 

        st.subheader("Key Performance Indicators(KPIs)")

        total_categories = len(df)

        total_installs = df["Total_Installs"].sum()

        total_reviews = df["Total_Reviews"].sum()

        top_category = df.loc[
            df["Composite_Score"].idxmax(),
            "Category"
        ]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Categories Analysed",
            f"{total_categories:,}"
        )

        col2.metric(
            "Total Installs",
            f"{total_installs:,.0f}"
        )

        col3.metric(
            "Total Reviews",
            f"{total_reviews:,.0f}"
        )

        col4.metric(
            "Top Category",
            top_category
        )
 

        st.subheader("Top 3 Performing Categories")

        top_three = df.nlargest(
            3, "Composite_Score"
        )[["Category", "Composite_Score"]]

        st.dataframe(
            top_three,
            hide_index=True,
            width="stretch"
        )
 

        st.subheader("Bottom 3 Performing Categories")

        bottom_three = df.nsmallest(
            3, "Composite_Score"
        )[["Category", "Composite_Score"]]

        st.dataframe(
            bottom_three,
            hide_index=True,
            width="stretch"
        ) 

    st.subheader("Clustered Heatmap")

    try:
        heatmap_html = heatmap_path.read_text(encoding="utf-8")
        if not heatmap_html.strip():
            raise ValueError("The heatmap file is empty.")
    except FileNotFoundError:
        st.error("File not found")
    else:
        st.iframe(heatmap_html, height=750, alt="Clustered category heatmap")

 
else:

    st.info(
        "Dashboard is available only between "
        "3:00 PM and 5:00 PM IST."
    )
