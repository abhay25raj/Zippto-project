# %% Setup
import numpy as np
import pandas as pd

o = pd.read_csv("data/orders_clean.csv.gz", parse_dates=["ts"])
dq = pd.read_csv("data/data_quality.csv").set_index("issue").rows_affected
s = o[o.since_launch]
g = s.groupby(np.where(s.night, "night", "day"))

# %% The 12 questions
print("Q1 delivered orders:", len(o))
net = s.groupby("city")[["gmv", "refund"]].sum()
print("Q2 net GMV:\n", (net.gmv - net.refund).sort_values(ascending=False).round(0))
print("Q3 night share %:", round(100 * s.night.mean(), 2))
print("Q4 AOV:\n", g.gmv.mean().round(2))
print("Q5 on-time %:\n", (100 * g.on_time.mean()).round(2))
print("Q6 margin per order:\n", g.cm.mean().round(2))
print("Q7 night margin by city:\n", s[s.night].groupby("city").cm.mean().sort_values().round(2))
per_cust = s[s.night].groupby("customer_id").size()
print("Q8 night repeat %:", round(100 * (per_cust >= 2).mean(), 2))
print("Q9 refund rate %:\n", (100 * g.refund.sum() / g.gmv.sum()).round(2))
print("Q10 duplicates removed:", dq["Duplicate orders"])
print("Q11 raw UTC rows:", dq["UTC timestamps"])

# %% M2: unit economics by hour band and city (since launch)
cols = ["cm_before_store", "store_cost", "cm"]
print(s.groupby("hour_band")[cols].mean().round(2))
print(s.groupby(["city", "night"])[cols].mean().round(2))

# %% M4: per-user table (all assigned users, including those with no orders)
u = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id")
night = s[s.night].groupby("customer_id")
u["orders"] = night.size()
u["gmv"] = night.gmv.sum()
u["night_margin"] = night.cm_before_store.sum()
u["total_margin"] = s.groupby("customer_id").cm_before_store.sum()
u["day_orders"] = s[~s.night].groupby("customer_id").size()
u["pre_orders"] = o[~o.since_launch].groupby("customer_id").size()
u = u.fillna(0)
u["converted"] = (u.orders > 0).astype(float)
t, c = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]
print("Q12 night orders per user:", t.orders.mean(), c.orders.mean(),
      "lift %:", round(100 * (t.orders.mean() / c.orders.mean() - 1), 2))

# %% Randomisation checks
cust = pd.read_csv("data/customers.csv").set_index("customer_id")
u = u.join(cust)
print(u.groupby("experiment_group").size())
print(pd.crosstab(u.experiment_group, u.city, normalize="index").round(3))
print(u.groupby("experiment_group").pre_orders.mean())
print(pd.to_datetime(u.signup_date).groupby(u.experiment_group).median())
t, c = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]

# %% Effects with 95% bootstrap confidence intervals (resampling users)
rng = np.random.default_rng(42)
def boot(a, b, n=2000):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(n)]
    return np.percentile(d, [2.5, 97.5])

rows = []
for m in ["converted", "orders", "night_margin", "total_margin", "day_orders", "pre_orders"]:
    lo, hi = boot(t[m], c[m])
    rows.append([m, t[m].mean(), c[m].mean(), t[m].mean() - c[m].mean(), lo, hi])
# AOV: ratio metric, so resample users and divide the sums
def aov_diff():
    i, j = rng.integers(0, len(t), len(t)), rng.integers(0, len(c), len(c))
    return (t.gmv.values[i].sum() / t.orders.values[i].sum()
            - c.gmv.values[j].sum() / c.orders.values[j].sum())
lo, hi = np.percentile([aov_diff() for _ in range(2000)], [2.5, 97.5])
a, b = t.gmv.sum() / t.orders.sum(), c.gmv.sum() / c.orders.sum()
rows.append(["night_aov", a, b, a - b, lo, hi])
res = pd.DataFrame(rows, columns=["metric", "free", "control", "diff", "ci_low", "ci_high"])
print(res.round(4).to_string(index=False))
res.to_csv("data/experiment_results.csv", index=False)

# %% Novelty check: lift by week
size = u.experiment_group.value_counts()
w = s[s.night].groupby(["week", "group"]).size().unstack() / size
w["lift_pct"] = 100 * (w.free_delivery / w.control - 1)
print(w.round(4))
w.to_csv("data/weekly_lift.csv")
