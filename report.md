# Zippto Night Owl: report

## M1 Data quality
340,249 raw rows. 316,981 delivered orders after cleaning.

| Issue | Rows affected | Fix | Rows after |
|---|---|---|---|
| UTC timestamps | 102,224 | add 5h30m | 340,249 |
| City spellings | 102,359 | map to 4 names | 340,249 |
| Duplicate orders | 3,702 | one row per order_id | 336,547 |
| Test orders | 900 | drop | 335,647 |
| Refund rows | 10,005 | link to original order | 335,647 |
| Cancelled orders | 8,661 | drop (keep delivered) | 316,981 |

## M2 Unit economics (since launch)
Night orders earn +Rs 48.71 before store cost and lose Rs 21.52 after it. Day orders earn Rs 97.17.
By hour band (margin per order): 00-04 -21.52, 04-08 98.44, 08-12 97.48, 12-16 98.88, 16-20 97.48, 20-24 95.17.
Night margin by city: Hyderabad -52.14, Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77.
Margin per order by hour band and city (Rs):

| Hour band | Bengaluru | Gurugram | Hyderabad | Mumbai |
|---|---|---|---|---|
| 00-04 | -1.77 | -50.65 | -52.14 | -9.41 |
| 04-08 | 100.88 | 95.82 | 99.90 | 96.56 |
| 08-12 | 97.19 | 98.52 | 96.47 | 97.80 |
| 12-16 | 99.62 | 98.96 | 98.05 | 98.52 |
| 16-20 | 96.97 | 98.29 | 97.89 | 97.32 |
| 20-24 | 94.44 | 95.43 | 95.72 | 95.52 |

Assumptions: refunds are not deducted from margin; store cost covers 56 nights and is spread by city over night orders.

## M3 The 12 questions
Variables o, s, g, u, dq are defined in analysis.py.

| # | Answer | Query |
|---|---|---|
| 1 | 316,981 | `len(o)` |
| 2 | Bengaluru Rs 32,123,772; Mumbai Rs 29,164,027; Gurugram Rs 17,017,373; Hyderabad Rs 16,815,853 | `s.groupby('city')[['gmv','refund']].sum().eval('gmv-refund').sort_values()` |
| 3 | 16.89% | `s.night.mean()*100` |
| 4 | Night Rs 475.08; day Rs 575.30 | `g.gmv.mean()` |
| 5 | Night 80.31%; day 66.58% | `g.on_time.mean()*100` |
| 6 | Night -Rs 21.52; day Rs 97.17 | `g.cm.mean()` |
| 7 | Hyderabad | `s[s.night].groupby('city').cm.mean().idxmin()` |
| 8 | 85.72% | `(s[s.night].groupby('customer_id').size()>=2).mean()*100` |
| 9 | Night 2.72%; day 1.81% | `g.refund.sum()/g.gmv.sum()*100` |
| 10 | 3,702 | `dq['Duplicate orders']` |
| 11 | 102,224 | `dq['UTC timestamps']` |
| 12 | Free 0.747; control 0.650; lift 14.85% | `u.groupby('experiment_group').orders.mean()` |

## M4 Experiment (per assigned user; 95% bootstrap CI for free minus control)
Groups are balanced: 21,098 vs 20,902 users, similar city mix, signup dates and pre-launch orders. Group size test p = 0.34; city mix chi-square p = 0.49. A CI that excludes zero means significant at 5%.

| Metric | Free | Control | Difference (95% CI) |
|---|---|---|---|
| Conversion | 21.53% | 21.18% | +0.35 pts (-0.41 to +1.14) |
| Night orders | 0.747 | 0.650 | +0.097 (0.068 to 0.125) |
| Night AOV | Rs 475.54 | Rs 474.54 | +0.99 (-4.16 to 5.81) |
| Night margin before store cost | Rs 27.82 | Rs 40.30 | -12.48 (-14.18 to -10.83) |
| Total margin before store cost | Rs 364.37 | Rs 371.84 | -7.47 (-13.54 to -1.30) |

Novelty: weekly lift fell from 36.6% (week 9) to 27.2, 12.0, 14.4, 10.2, 12.5, 7.5 and 0.0% (week 16).

## M7 AI judgment
AI helped with: cleaning code, metrics, bootstrap, dashboard and drafting.
How I checked it: [write only checks you did yourself, e.g. traced 5 orders from raw to clean, recomputed one city's GMV]
One place it was wrong: it first called the dashboard optional, but M5 makes it mandatory.
