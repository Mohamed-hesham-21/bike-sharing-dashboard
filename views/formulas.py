import numpy as np
import pandas as pd
import streamlit as st
from scipy import stats

from utils.utils import footer, get_data, sidebar_profile

df = get_data()
sidebar_profile()

st.title("🧮 Formulas & Methods")
st.markdown(
    "Every statistic behind this project, written as a formula, explained in plain words, "
    "and **computed live from the dataset** so you can see the real number next to the math."
)


def fmt_p(p: float) -> str:
    return "< 1e-300" if p < 1e-300 else f"{p:.2e}"


def metrics_row(items: list[tuple[str, str]]) -> None:
    for c, (label, value) in zip(st.columns(len(items)), items):
        c.metric(label, value)


@st.cache_data
def vif_series(cols: tuple) -> pd.Series:
    X = df[list(cols)].to_numpy(float)
    out = {}
    for i, name in enumerate(cols):
        y = X[:, i]
        A = np.column_stack([np.ones(len(X)), np.delete(X, i, axis=1)])
        beta, *_ = np.linalg.lstsq(A, y, rcond=None)
        resid = y - A @ beta
        r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
        out[name] = 1 / (1 - r2) if r2 < 1 else np.inf
    return pd.Series(out)


@st.cache_data
def acf_at(lags: tuple) -> dict:
    grid = pd.date_range("2011-01-01", "2012-12-31 23:00", freq="h")
    stamp = df["dteday"] + pd.to_timedelta(df["hr"], unit="h")
    y = df.set_index(stamp)["cnt"].reindex(grid).fillna(0).to_numpy(float)
    d = y - y.mean()
    denom = (d ** 2).sum()
    return {k: float((d[:-k] * d[k:]).sum() / denom) for k in lags}


@st.cache_data
def daily_anomaly() -> pd.DataFrame:
    daily = df.groupby("dteday")["cnt"].sum()
    med = daily.rolling(31, center=True, min_periods=15).median()
    return pd.DataFrame({"cnt": daily, "median": med, "dev": (daily - med) / med * 100})


@st.cache_data
def group_tests() -> dict:
    wd = df.loc[df["workingday"] == 1, "casual"]
    nwd = df.loc[df["workingday"] == 0, "casual"]
    u, pu = stats.mannwhitneyu(wd, nwd)
    t, pt = stats.ttest_ind(wd, nwd, equal_var=False)
    h, ph = stats.kruskal(*[g["cnt"].to_numpy() for _, g in df.groupby("hr")])
    return {"n1": len(wd), "n2": len(nwd), "u": u, "pu": pu, "t": t, "pt": pt, "h": h, "ph": ph}


tabs = st.tabs(["1 · Data prep", "2 · Distributions", "3 · Relationships",
                "4 · Hypothesis tests", "5 · Time series", "6 · Modeling ideas"])

with tabs[0]:
    st.subheader("Converting normalised weather back to real units")
    st.latex(r"T_{^\circ\mathrm{C}} = t_{\mathrm{norm}} \times 41,\quad "
             r"T^{\mathrm{feel}}_{^\circ\mathrm{C}} = a_{\mathrm{norm}} \times 50,\quad "
             r"H_{\%} = h_{\mathrm{norm}} \times 100,\quad "
             r"W_{\mathrm{km/h}} = w_{\mathrm{norm}} \times 67")
    st.markdown("The dataset stores weather divided by a fixed maximum. Multiplying by that maximum gives readable units.")
    metrics_row([("Mean temperature", f"{df['temp_c'].mean():.1f} °C"),
                 ("Coldest hour", f"{df['temp_c'].min():.1f} °C"),
                 ("Hottest hour", f"{df['temp_c'].max():.1f} °C")])

    st.subheader("Calendar rule check")
    st.latex(r"\mathrm{workingday} = 1 \iff \mathrm{weekday}\in\{1,\dots,5\}\ \wedge\ \mathrm{holiday}=0")
    expected = ((df["weekday"].isin([1, 2, 3, 4, 5])) & (df["holiday"] == 0)).astype(int)
    st.markdown("A working day is Monday to Friday and not a holiday. Testing it against every row:")
    metrics_row([("Rows following the rule", f"{(df['workingday'] == expected).mean():.1%}")])

    st.subheader("Missing hours")
    st.latex(r"\text{missing} = \underbrace{731 \times 24}_{\text{full grid}} - N")
    full = 731 * 24
    metrics_row([("Expected hours", f"{full:,}"), ("Rows present (N)", f"{len(df):,}"),
                 ("Missing", f"{full - len(df):,} ({(full - len(df)) / full:.2%})")])

with tabs[1]:
    st.subheader("Overdispersion index")
    st.latex(r"\phi = \frac{\operatorname{Var}(Y)}{\mathbb{E}[Y]}")
    st.markdown("For a Poisson count, variance equals the mean, so φ = 1. Values far above 1 mean the counts are much "
                "more spread out than Poisson allows, which rules out a plain Poisson model.")
    metrics_row([(f"φ  ({c})", f"{df[c].var() / df[c].mean():.1f}") for c in ["cnt", "registered", "casual"]])

    st.subheader("Negative binomial dispersion (method of moments)")
    st.latex(r"\operatorname{Var}(Y)=\mu+\alpha\mu^{2}\quad\Rightarrow\quad "
             r"\hat\alpha=\frac{s^{2}-\bar y}{\bar y^{2}}")
    st.markdown("This extra-variance term α is what a negative binomial model adds on top of Poisson.")
    mu, s2 = df["cnt"].mean(), df["cnt"].var()
    metrics_row([("Mean (ȳ)", f"{mu:.1f}"), ("Variance (s²)", f"{s2:,.0f}"), ("α̂ for cnt", f"{(s2 - mu) / mu ** 2:.2f}")])

    st.subheader("Skewness and variance-stabilising transforms")
    st.latex(r"g_1=\frac{1}{n}\sum_{i=1}^{n}\left(\frac{y_i-\bar y}{s}\right)^{3},\qquad "
             r"y'=\sqrt{y}\quad\text{or}\quad y'=\ln(1+y)")
    st.markdown("Skewness measures lopsidedness (0 is symmetric). A transform pulls the long right tail in. "
                "Values here use the standard sample-adjusted skewness.")
    cols = ["cnt", "registered", "casual"]
    st.dataframe(pd.DataFrame({
        "Raw": [df[c].skew() for c in cols],
        "√y": [np.sqrt(df[c]).skew() for c in cols],
        "ln(1+y)": [np.log1p(df[c]).skew() for c in cols],
    }, index=cols).round(3), width="stretch")

    st.subheader("Outlier fence (IQR rule)")
    st.latex(r"\text{upper fence}=Q_3+1.5\,(Q_3-Q_1)")
    q1, q3 = df["cnt"].quantile([0.25, 0.75])
    fence = q3 + 1.5 * (q3 - q1)
    metrics_row([("Q1", f"{q1:.0f}"), ("Q3", f"{q3:.0f}"), ("Upper fence", f"{fence:.1f}"),
                 ("Hours above fence", f"{(df['cnt'] > fence).mean():.2%}")])
    st.caption("These high hours are real rush-hour peaks, so they are kept in the analysis.")

with tabs[2]:
    st.subheader("Pearson and Spearman correlation")
    st.latex(r"r=\frac{\sum_i (x_i-\bar x)(y_i-\bar y)}{\sqrt{\sum_i (x_i-\bar x)^2}\,\sqrt{\sum_i (y_i-\bar y)^2}},"
             r"\qquad \rho = r\big(\operatorname{rank}(x),\operatorname{rank}(y)\big)")
    st.markdown("Pearson r measures straight-line association. Spearman ρ works on ranks, so it also catches curved "
                "but consistently rising or falling patterns.")
    rows = [{"Feature": c, "Pearson r": df[c].corr(df["cnt"]),
             "Spearman ρ": df[c].corr(df["cnt"], method="spearman")}
            for c in ["temp", "hum", "windspeed", "hr", "weathersit"]]
    st.dataframe(pd.DataFrame(rows).set_index("Feature").round(3), width="stretch")

    st.subheader("A confounding example: wind speed")
    day = df[df["hr"].between(8, 19)]
    metrics_row([("r(wind, cnt), all hours", f"{df['windspeed'].corr(df['cnt']):+.3f}"),
                 ("r(wind, cnt), 8:00–19:00", f"{day['windspeed'].corr(day['cnt']):+.3f}")])
    st.caption("Calm readings cluster at night when few people ride, so the overall sign is misleading. "
               "Restricting to daytime hours flips it.")

    st.subheader("Variance inflation factor (multicollinearity)")
    st.latex(r"\mathrm{VIF}_j=\frac{1}{1-R_j^{2}}")
    st.markdown(r"$R_j^2$ comes from regressing feature $j$ on all other features. Values above about 10 mean the "
                "feature is largely a copy of the others.")
    feats = ("season", "yr", "mnth", "hr", "holiday", "weekday", "workingday", "weathersit",
             "temp", "atemp", "hum", "windspeed")
    v_all = vif_series(feats)
    v_drop = vif_series(tuple(f for f in feats if f != "atemp"))
    c1, c2 = st.columns(2)
    c1.markdown("**With `temp` and `atemp`**")
    c1.dataframe(v_all.round(2).rename("VIF"), width="stretch")
    c2.markdown("**After dropping `atemp`**")
    c2.dataframe(v_drop.round(2).rename("VIF"), width="stretch")

    st.subheader("Casual share and year-over-year growth")
    st.latex(r"\text{casual share}=\frac{\sum \mathrm{casual}}{\sum \mathrm{cnt}},\qquad "
             r"g=\frac{\bar y_{2012}}{\bar y_{2011}}-1")
    m = df.groupby("yr")["cnt"].mean()
    metrics_row([("Casual share", f"{df['casual'].sum() / df['cnt'].sum():.1%}"),
                 ("Mean/hour 2011", f"{m[0]:.1f}"), ("Mean/hour 2012", f"{m[1]:.1f}"),
                 ("Growth g", f"{m[1] / m[0] - 1:+.1%}")])

with tabs[3]:
    gt = group_tests()
    st.markdown("Counts are skewed, so rank-based tests are used alongside Welch's t-test. "
                "Example: casual rentals on working days vs non-working days.")
    st.subheader("Mann–Whitney U")
    st.latex(r"U=n_1 n_2+\frac{n_1(n_1+1)}{2}-R_1")
    metrics_row([("n (working)", f"{gt['n1']:,}"), ("n (non-working)", f"{gt['n2']:,}"),
                 ("U", f"{gt['u']:.3e}"), ("p-value", fmt_p(gt["pu"]))])
    st.subheader("Welch's t-test")
    st.latex(r"t=\frac{\bar x_1-\bar x_2}{\sqrt{\dfrac{s_1^{2}}{n_1}+\dfrac{s_2^{2}}{n_2}}}")
    metrics_row([("t", f"{gt['t']:.2f}"), ("p-value", fmt_p(gt["pt"]))])
    st.subheader("Kruskal–Wallis H")
    st.latex(r"H=\frac{12}{N(N+1)}\sum_{g}\frac{R_g^{2}}{n_g}-3(N+1)")
    st.markdown("Does total demand differ across the 24 hours of the day?")
    metrics_row([("H (by hour)", f"{gt['h']:,.0f}"), ("p-value", fmt_p(gt["ph"]))])
    st.caption("A tiny p-value says the groups are very unlikely to share one distribution. "
               "It does not say how large the difference is, so effect sizes still matter.")

with tabs[4]:
    st.subheader("Autocorrelation function")
    st.latex(r"\hat\rho(k)=\frac{\sum_{t=1}^{n-k}(y_t-\bar y)(y_{t+k}-\bar y)}{\sum_{t=1}^{n}(y_t-\bar y)^{2}}")
    st.markdown("How strongly demand now resembles demand k hours earlier. Missing hours are filled with 0 so every "
                "lag is a true clock-time gap.")
    a = acf_at((1, 24, 168))
    metrics_row([("Lag 1 hour", f"{a[1]:.3f}"), ("Lag 24 hours (1 day)", f"{a[24]:.3f}"),
                 ("Lag 168 hours (1 week)", f"{a[168]:.3f}")])
    st.caption("The weekly lag is the strongest because the same hour a week earlier shares both the daily rhythm "
               "and the working-day pattern.")

    st.subheader("Rolling average and anomaly score")
    st.latex(r"\bar y^{(7)}_d=\frac{1}{7}\sum_{j=-3}^{3}y_{d+j},\qquad "
             r"\Delta_d=100\cdot\frac{y_d-\operatorname{median}(y_{d-15},\dots,y_{d+15})}{\operatorname{median}(y_{d-15},\dots,y_{d+15})}")
    an = daily_anomaly()
    worst = an["dev"].idxmin()
    metrics_row([("Most unusual day", worst.strftime("%Y-%m-%d")),
                 ("Rentals that day", f"{an.loc[worst, 'cnt']:,.0f}"),
                 ("Local median", f"{an.loc[worst, 'median']:,.0f}"),
                 ("Δ", f"{an.loc[worst, 'dev']:.1f}%")])

with tabs[5]:
    st.subheader("Cyclical time encoding")
    st.latex(r"x_{\sin}=\sin\!\left(\frac{2\pi h}{24}\right),\qquad x_{\cos}=\cos\!\left(\frac{2\pi h}{24}\right)")
    st.markdown("Hour 23 and hour 0 are neighbours on the clock, but a raw number puts them 23 apart. "
                "The sine/cosine pair places them next to each other.")
    d_cyc = float(np.hypot(np.sin(2 * np.pi * 23 / 24) - np.sin(0), np.cos(2 * np.pi * 23 / 24) - np.cos(0)))
    metrics_row([("Raw distance, hour 23 → 0", "23"), ("Encoded distance", f"{d_cyc:.3f}")])

    st.subheader("Root mean squared logarithmic error")
    st.latex(r"\mathrm{RMSLE}=\sqrt{\frac{1}{n}\sum_{i=1}^{n}\big(\ln(1+\hat y_i)-\ln(1+y_i)\big)^{2}}")
    st.markdown("RMSLE judges errors in relative terms, which suits counts that range from a handful to nearly a thousand. "
                "Below is an in-sample comparison of two simple baselines, not a forecast.")
    y = df["cnt"].to_numpy(float)

    def rmsle(pred: np.ndarray) -> float:
        return float(np.sqrt(np.mean((np.log1p(pred) - np.log1p(y)) ** 2)))

    flat = rmsle(np.full(len(y), y.mean()))
    by_group = rmsle(df.groupby(["workingday", "hr"])["cnt"].transform("mean").to_numpy())
    metrics_row([("Overall mean only", f"{flat:.3f}"), ("Mean by hour × working day", f"{by_group:.3f}"),
                 ("Error reduction", f"{1 - by_group / flat:.0%}")])

    st.subheader("Predicting each rider group separately")
    st.latex(r"\hat y_{\mathrm{cnt}}=\left(e^{\hat z_{\mathrm{casual}}}-1\right)+\left(e^{\hat z_{\mathrm{registered}}}-1\right),"
             r"\qquad z=\ln(1+y)")
    st.markdown("Casual and registered riders react in opposite ways to working days, so each gets its own model on the "
                "log scale and the two predictions are added back on the count scale.")

footer()
