import numpy as np
import plotly.express as px
import streamlit as st

from utils.utils import (COLORS, DOW_ORDER, METRICS, MONTHS, SEASONS, WEATHER,
                   footer, get_data, sidebar_profile)

df = get_data()

st.sidebar.header("🔎 Filters")
metric_label = st.sidebar.radio("Rider type to analyse", list(METRICS), help="Changes the metric in most charts.")
col = METRICS[metric_label]

years = st.sidebar.multiselect("Year", [2011, 2012], default=[2011, 2012])
seasons = st.sidebar.multiselect("Season", list(SEASONS.values()), default=list(SEASONS.values()))
day_types = st.sidebar.multiselect("Day type", ["Working day", "Weekend", "Holiday"],
                                   default=["Working day", "Weekend", "Holiday"])
weathers = st.sidebar.multiselect("Weather", list(WEATHER.values()), default=list(WEATHER.values()))
hour_range = st.sidebar.slider("Hour of day", 0, 23, (0, 23))
t_lo, t_hi = int(np.floor(df["temp_c"].min())), int(np.ceil(df["temp_c"].max()))
temp_range = st.sidebar.slider("Temperature (°C)", t_lo, t_hi, (t_lo, t_hi))
st.sidebar.caption("Refresh the page to reset all filters.")
sidebar_profile()

mask = (
    df["year"].isin(years) & df["season_name"].isin(seasons) & df["day_type"].isin(day_types)
    & df["weather"].isin(weathers) & df["hr"].between(*hour_range) & df["temp_c"].between(*temp_range)
)
fdf = df[mask]

st.title("🚲 Capital Bikeshare Explorer")
st.markdown("**What drives bike-sharing demand in Washington, D.C.?** "
            "Explore two years of hourly rentals (2011–2012) by time, weather and rider type.")

if fdf.empty:
    st.warning("No data matches the current filters. Widen your selection in the sidebar.")
    st.stop()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric(metric_label if metric_label.startswith("Total") else f"Total {metric_label.lower()}",
          f"{fdf[col].sum():,.0f}")
k2.metric("Average per hour", f"{fdf[col].mean():,.1f}")
peak_hr = int(fdf.groupby("hr")[col].mean().idxmax())
k3.metric("Busiest hour of day", f"{peak_hr}:00")
k4.metric("Casual share of rentals", f"{fdf['casual'].sum() / fdf['cnt'].sum():.1%}")
if {2011, 2012}.issubset(set(fdf["year"].unique())):
    m = fdf.groupby("year")[col].mean()
    k5.metric("Growth 2012 vs 2011 (avg/hour)", f"{m[2012] / m[2011] - 1:+.1%}")
else:
    k5.metric("Growth 2012 vs 2011", "n/a", help="Select both years to see growth.")
st.caption(f"Showing {len(fdf):,} of {len(df):,} hourly records.")

y_title = f"Avg {metric_label.lower()} per hour"
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["🕒 When do people ride?", "🌦️ Does weather matter?", "👥 Who rides?", "📈 Growth over time", "🗓️ Week heatmap"])

with tab1:
    st.subheader("When do people ride?")
    g = fdf.groupby(["hr", "day_type"])[col].mean().reset_index()
    fig = px.line(g, x="hr", y=col, color="day_type", markers=True, color_discrete_map=COLORS,
                  labels={"hr": "Hour of day", col: y_title, "day_type": "Day type"})
    fig.update_layout(xaxis=dict(dtick=2), legend_title_text="")
    st.plotly_chart(fig, width="stretch")
    st.caption("Working days show two commuter spikes (~8 AM and ~5–6 PM). Weekends show one broad midday peak.")

with tab2:
    st.subheader("Does weather matter?")
    c1, c2 = st.columns(2)
    with c1:
        t = fdf.assign(tb=(fdf["temp_c"] / 2).round() * 2).groupby("tb")[col].agg(["mean", "count"]).reset_index()
        t = t[t["count"] >= 20]
        if t.empty:
            st.info("Not enough data in this selection for a temperature curve.")
        else:
            fig = px.line(t, x="tb", y="mean", markers=True,
                          labels={"tb": "Temperature (°C, 2° bins)", "mean": y_title})
            fig.update_traces(line_color="#D97736")
            fig.update_layout(title="Demand vs temperature")
            st.plotly_chart(fig, width="stretch")
    with c2:
        w = fdf.groupby("weather")[col].agg(["mean", "count"]).reindex(list(WEATHER.values())).dropna().reset_index()
        w["label"] = w["weather"] + "<br>(n=" + w["count"].astype(int).astype(str) + ")"
        fig = px.bar(w, x="label", y="mean", text=w["mean"].round(0),
                     labels={"label": "", "mean": y_title}, color_discrete_sequence=["#2B4C7E"])
        fig.update_layout(title="Demand by weather condition")
        st.plotly_chart(fig, width="stretch")
    h = fdf.dropna(subset=["hum_pct"]).assign(hb=lambda d: (d["hum_pct"] / 5).round() * 5)
    h = h.groupby("hb")[col].agg(["mean", "count"]).reset_index()
    h = h[h["count"] >= 20]
    if not h.empty:
        fig = px.line(h, x="hb", y="mean", markers=True,
                      labels={"hb": "Relative humidity (%, 5% bins)", "mean": y_title})
        fig.update_traces(line_color="#1B7F79")
        fig.update_layout(title="Demand vs humidity")
        st.plotly_chart(fig, width="stretch")
    st.caption("Riding rises with warmth and flattens above ~35 °C; humid and rainy hours see far fewer rentals.")

with tab3:
    st.subheader("Who rides?")
    c1, c2 = st.columns(2)
    with c1:
        mm = fdf.groupby("mnth")[["registered", "casual"]].mean().reset_index()
        mm["month"] = mm["mnth"].map(lambda m: MONTHS[m - 1])
        long = mm.melt(id_vars=["mnth", "month"], value_vars=["registered", "casual"],
                       var_name="Rider type", value_name="avg")
        fig = px.bar(long, x="month", y="avg", color="Rider type", barmode="stack",
                     category_orders={"month": MONTHS},
                     color_discrete_map={"registered": "#1B7F79", "casual": "#D97736"},
                     labels={"month": "", "avg": "Avg rentals per hour"})
        fig.update_layout(title="Registered vs casual by month")
        st.plotly_chart(fig, width="stretch")
    with c2:
        s = fdf.groupby("day_type")[["casual", "cnt"]].sum()
        s["share"] = s["casual"] / s["cnt"] * 100
        s = s.reset_index()
        fig = px.bar(s, x="day_type", y="share", text=s["share"].round(1).astype(str) + "%",
                     color="day_type", color_discrete_map=COLORS,
                     labels={"day_type": "", "share": "Casual share of rentals (%)"})
        fig.update_layout(title="Casual share by day type", showlegend=False)
        st.plotly_chart(fig, width="stretch")
    st.caption("Registered riders (mostly commuters) are ~80% of demand; casual riders appear on weekends and in warm months.")

with tab4:
    st.subheader("Growth over time")
    ym = fdf.groupby(["year", "mnth"])[col].mean().reset_index()
    ym["month"] = ym["mnth"].map(lambda m: MONTHS[m - 1])
    ym["year"] = ym["year"].astype(str)
    fig = px.line(ym, x="month", y=col, color="year", markers=True, category_orders={"month": MONTHS},
                  color_discrete_map={"2011": "#6C8EAD", "2012": "#1F4E79"},
                  labels={"month": "", col: y_title, "year": "Year"})
    fig.update_layout(title="Monthly average: 2011 vs 2012")
    st.plotly_chart(fig, width="stretch")
    d = fdf.groupby("dteday")[col].sum().reset_index()
    d["7-day average"] = d[col].rolling(7, center=True, min_periods=1).mean()
    fig = px.line(d, x="dteday", y=[col, "7-day average"],
                  labels={"dteday": "", "value": f"Daily {metric_label.lower()}", "variable": ""})
    fig.update_layout(title="Daily totals (dips are storms and holidays)")
    st.plotly_chart(fig, width="stretch")
    st.caption("Daily totals depend on which hours your filters keep, so they shrink if you narrow the hour range.")

with tab5:
    st.subheader("Week heatmap")
    p = fdf.pivot_table(index="dow", columns="hr", values=col, aggfunc="mean")
    p = p.reindex([d for d in DOW_ORDER if d in p.index])
    fig = px.imshow(p, aspect="auto", color_continuous_scale="YlGnBu",
                    labels={"x": "Hour of day", "y": "", "color": y_title})
    st.plotly_chart(fig, width="stretch")

st.divider()
st.subheader("🔍 What your current selection shows")
notes = [f"The busiest hour is **{peak_hr}:00**, averaging **{fdf.groupby('hr')[col].mean().max():,.0f}** "
         f"{metric_label.lower()} per hour."]
wm = fdf.groupby("weather")[col].mean()
if "Clear / partly cloudy" in wm and "Light rain / snow" in wm:
    drop = wm["Light rain / snow"] / wm["Clear / partly cloudy"] - 1
    notes.append(f"Light rain or snow changes demand by **{drop:+.0%}** compared with clear weather.")
for n in notes:
    st.markdown(f"- {n}")

st.header("✅ Conclusions (full dataset)")
st.markdown("""
1. **Time of day matters most.** On working days people ride to and from work, with peaks around 8 AM and 5–6 PM.
   On weekends and holidays, riding is a relaxed midday activity peaking around 1–2 PM.
2. **Weather is the next big driver.** Demand climbs steadily as it warms up and levels off in extreme heat (above about 35 °C).
   Humid or rainy hours are much quieter: light rain or snow cuts average demand by roughly 45% compared with clear skies.
3. **Two kinds of riders behave differently.** Registered riders (about 81% of all rentals) are commuters who ride all year.
   Casual riders (about 19%) show up mainly on weekends and in warm months, and they cancel first when the weather turns bad.
4. **The system grew fast.** Rentals rose about 65% from 2011 to 2012, so any forecast needs to account for this upward trend.
5. **Big dips are real events, not errors.** The lowest days line up with storms and holidays (for example, late October 2012),
   so they should be explained rather than deleted.

**Bottom line:** To predict or plan bike supply, look first at the hour and day type, then at temperature and rain,
and treat commuters and casual riders as two separate groups.
""")

with st.expander("ℹ️ Data notes and caveats"):
    st.markdown("""
- **Source:** UCI *Bike Sharing Dataset* (Capital Bikeshare, Washington D.C., 2011–2012), file `hour.csv`, 17,379 hourly rows.
- **Season labels corrected:** the dataset's Readme labels do not match the dates; code 1 is actually winter.
- **Humidity:** 22 rows with 0% humidity (one day in March 2011) are a sensor failure and are excluded from the humidity chart.
- **Missing hours:** about 0.9% of hours are absent (storms, very quiet nights, daylight-saving change).
- **Heavy rain/snow** has only 3 hourly records, so treat that bar with caution.
- This is observational data: it shows associations, not proof of cause.
""")

footer()
