from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from config.my_info import PROFILE

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "hour.csv"
DOW_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASONS = {1: "Winter", 2: "Spring", 3: "Summer", 4: "Fall"}
WEATHER = {1: "Clear / partly cloudy", 2: "Mist / cloudy", 3: "Light rain / snow", 4: "Heavy rain / snow"}
METRICS = {"Total rentals": "cnt", "Registered riders": "registered", "Casual riders": "casual"}
COLORS = {"Working day": "#2B4C7E", "Weekend": "#D97736", "Holiday": "#B83A4B"}


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["dteday"])
    df["year"] = df["yr"].map({0: 2011, 1: 2012})
    df["month"] = df["mnth"].map(lambda m: MONTHS[m - 1])
    df["season_name"] = df["season"].map(SEASONS)
    df["weather"] = df["weathersit"].map(WEATHER)
    df["day_type"] = np.where(df["holiday"] == 1, "Holiday",
                              np.where(df["workingday"] == 1, "Working day", "Weekend"))
    df["dow"] = df["dteday"].dt.day_name()
    df["temp_c"] = df["temp"] * 41
    df["hum_pct"] = df["hum"] * 100
    df.loc[df["hum_pct"] == 0, "hum_pct"] = np.nan
    return df


def get_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        st.error("Missing `data/hour.csv`. Download it from the UCI Bike Sharing Dataset and place it in the `data/` folder.")
        st.stop()
    return load_data(DATA_PATH)


def profile_links() -> list[tuple[str, str]]:
    p = PROFILE
    links = [("GitHub", p.get("github")), ("LinkedIn", p.get("linkedin")), ("Website", p.get("website"))]
    if p.get("email"):
        links.append(("Email", f"mailto:{p['email']}"))
    return [(label, url) for label, url in links if url]


def sidebar_profile() -> None:
    with st.sidebar:
        st.divider()
        st.markdown(f"**{PROFILE['name']}**")
        if PROFILE.get("role"):
            st.caption(PROFILE["role"])
        links = profile_links()
        if links:
            st.markdown(" · ".join(f"[{label}]({url})" for label, url in links))


def footer() -> None:
    st.divider()
    st.caption(f"Built by {PROFILE['name']} · Data: UCI Bike Sharing Dataset (Capital Bikeshare, 2011–2012)")
