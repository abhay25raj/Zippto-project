import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    cols = ["customer_id", "store_id", "city", "week", "hour", "hour_band", "group",
            "gmv", "cm", "on_time"]
    return pd.read_csv("data/orders_clean.csv.gz", usecols=cols)

d = load()
st.title("Zippto Night Owl")
for col, label in [("city", "City"), ("hour_band", "Hour band"), ("week", "Week (launch = 9)"),
                   ("group", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].dropna().unique()))
    if pick:
        d = d[d[col].isin(pick)]
if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

def repeat_rate(x):
    return 100 * (x.groupby("customer_id").size() >= 2).mean()

k = st.columns(6)
k[0].metric("Orders", f"{len(d):,}")
k[1].metric("GMV", f"₹{d.gmv.sum() / 1e7:.2f} cr")
k[2].metric("AOV", f"₹{d.gmv.mean():.0f}")
k[3].metric("Margin / order", f"₹{d.cm.mean():.1f}")
k[4].metric("Repeat rate", f"{repeat_rate(d):.1f}%")
k[5].metric("On-time", f"{100 * d.on_time.mean():.1f}%")

def table(x, by):
    g = x.groupby(by)
    out = g.agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
                margin_per_order=("cm", "mean"), on_time=("on_time", "mean"))
    out["on_time"] *= 100
    per = x.groupby([by, "customer_id"]).size()
    out["repeat_pct"] = (per >= 2).groupby(level=0).mean() * 100
    return out.round(1)

weekly = table(d, "week")
for name in ["orders", "gmv", "aov", "margin_per_order", "repeat_pct", "on_time"]:
    st.subheader(name.replace("_", " ").title() + " by week")
    st.line_chart(weekly[name])

st.subheader("Drill-down")
st.dataframe(table(d, "city"))
city = st.selectbox("City", sorted(d.city.unique()))
sub = d[d.city == city]
st.dataframe(table(sub, "store_id"))
store = st.selectbox("Store", sorted(sub.store_id.unique()))
st.dataframe(table(sub[sub.store_id == store], "hour"))
