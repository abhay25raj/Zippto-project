import json
import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28")
raw = pd.read_csv("data/orders.csv.gz")
log = []
def step(issue, n, fix, after):
    log.append([issue, n, fix, after])

o = raw.copy()
utc = o.created_at.str.endswith("Z")
o["ts"] = pd.to_datetime(o.created_at.str.rstrip("Z"), format="mixed")
o.loc[utc, "ts"] += pd.Timedelta("5h30m")
step("UTC timestamps", int(utc.sum()), "add 5h30m", len(o))

names = {"bombay": "Mumbai", "mumbai": "Mumbai", "blr": "Bengaluru", "bangalore": "Bengaluru",
         "bengaluru": "Bengaluru", "gurgaon": "Gurugram", "gurugram": "Gurugram",
         "hyd": "Hyderabad", "hyderabad": "Hyderabad"}
city = o.city.str.strip().str.lower().map(names)
assert city.notna().all()
step("City spellings", int((city != o.city).sum()), "map to 4 names", len(o))
o["city"] = city

n = len(o); o = o.drop_duplicates("order_id")
step("Duplicate orders", n - len(o), "keep one row per order_id", len(o))
n = len(o); o = o[~o.is_test].copy()
step("Test orders", n - len(o), "drop", len(o))
n = len(o)
refunds = o[o.status == "REFUNDED"]
step("Refund rows (negative)", len(refunds), "link to order by id without -R", n)
cancelled = int((o.status == "CANCELLED").sum())
o = o[o.status == "DELIVERED"].copy()
step("Cancelled orders", cancelled, "keep delivered only", len(o))

ref = -refunds.groupby(refunds.order_id.str.removesuffix("-R")).gmv.sum()
o["refund"] = o.order_id.map(ref).fillna(0)
print("Refunds matched to a delivered order:", ref.index.isin(o.order_id).mean())

o["night"] = o.ts.dt.hour < 4
o["since_launch"] = o.ts >= LAUNCH
o["on_time"] = o.delivered_minutes <= o.promised_minutes
o["week"] = (o.ts.dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
o["hour"] = o.ts.dt.hour
o["hour_band"] = pd.cut(o.hour, [-1, 3, 7, 11, 15, 19, 23],
                        labels=["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"])

cost = json.load(open("data/cost_sheet.json"))
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
o["cm_before_store"] = (cost["gross_margin_on_goods"] * (o.gmv - o.discount) + o.delivery_fee
                        - o.hour.map(rider) - cost["packaging_cost_per_order"])

# Night store cost: every night-enabled store, every night, spread over the city's night orders
stores = pd.read_csv("data/stores.csv")
mask = o.night & o.since_launch
nights = (o.ts.max().normalize() - LAUNCH).days  # last date is a spill-over, not a full night
if (mask & (o.ts >= LAUNCH + pd.Timedelta(days=nights))).any():
    nights += 1
city_cost = stores[stores.night_enabled].groupby("city").size() * nights * cost["night_store_cost_per_store_per_night_inr"]
per_order = city_cost / o[mask].groupby("city").size()
o["store_cost"] = 0.0
o.loc[mask, "store_cost"] = o.loc[mask, "city"].map(per_order)
o["cm"] = o.cm_before_store - o.store_cost

exp = pd.read_csv("data/experiment_assignment.csv")
o["group"] = o.customer_id.map(exp.set_index("customer_id").experiment_group)

o.to_csv("data/orders_clean.csv.gz", index=False)
dq = pd.DataFrame(log, columns=["issue", "rows_affected", "fix", "rows_after"])
dq.to_csv("data/data_quality.csv", index=False)
print("Raw rows:", len(raw), "| nights costed:", nights)
print(dq.to_string(index=False))
