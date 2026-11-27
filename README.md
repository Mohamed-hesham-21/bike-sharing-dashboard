# 🚲 Capital Bikeshare Explorer

An interactive Streamlit dashboard that answers one question: **what drives bike-sharing demand in Washington, D.C.?**

🌐 **Live app:** https://bike-sharing-dashboard-mh.streamlit.app

## Pages

| Page | What it shows |
|---|---|
| 📊 Dashboard | KPIs, sidebar filters, five chart tabs, live takeaways and written conclusions |
| 🧮 Formulas | Every statistical method as a formula, explained in plain words, with its live value from the data |
| 👤 About | Author details, links and project background |

### Dashboard

| Section | Question it answers | Chart |
|---|---|---|
| KPIs | How big is demand, and when is it busiest? | Total rentals, average per hour, busiest hour, casual share, 2012-vs-2011 growth |
| When do people ride? | How does the day differ for commuters vs weekend riders? | Hourly line chart by day type |
| Does weather matter? | How do temperature, humidity and rain change demand? | Temperature curve, weather bars, humidity curve |
| Who rides? | Do registered and casual riders behave differently? | Stacked monthly bars, casual share by day type |
| Growth over time | Is the system growing? | Monthly 2011 vs 2012 lines, daily series with 7-day average |
| Week heatmap | Which hour/day combinations are busiest? | Day-of-week × hour heatmap |

**Filters:** rider type, year, season, day type, weather, hour range, temperature range.

### Formulas

Data preparation, overdispersion and negative binomial dispersion, skewness and transforms, Pearson/Spearman correlation,
variance inflation factor, Mann–Whitney, Welch and Kruskal–Wallis tests, autocorrelation, anomaly scoring,
cyclical encoding and RMSLE.

## Key findings

- Working days have two commuter peaks (~8 AM and ~5–6 PM); weekends peak around midday.
- Demand rises with temperature and drops sharply in humid or rainy hours.
- Registered riders (~81%) are commuters; casual riders (~19%) favour weekends and warm months.
- Rentals grew ~65% from 2011 to 2012.

## Data

[UCI Bike Sharing Dataset](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) (`hour.csv`, 17,379 hourly records, 2011–2012), based on Capital Bikeshare data.
Fanaee-T, H. & Gama, J. (2013), *Event labeling combining ensemble detectors and background knowledge*, Progress in Artificial Intelligence.

Cleaning applied in the app: weather values converted back to real units, season labels corrected to match the dates,
and 22 impossible 0%-humidity rows excluded from the humidity chart.

## Run locally

```bash
git clone https://github.com/Mohamed-hesham-21/bike-sharing-dashboard.git
cd bike-sharing-dashboard
uv venv
uv pip install -r requirements.txt
uv run streamlit run app.py
```

## Project structure

```
app.py                  page routing
config/
  my_info.py            author details shown in the app
utils/
  utils.py              data loading and shared helpers
views/
  dashboard.py          KPIs, filters, charts, conclusions
  formulas.py           formulas with live values
  about.py              author and project page
data/hour.csv           dataset
assets/                 optional profile photo and static files
.streamlit/config.toml  theme
requirements.txt        Python dependencies
```

