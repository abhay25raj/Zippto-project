import re
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, Image, Spacer

o = pd.read_csv("data/orders_clean.csv.gz")
s = o[o.since_launch & o.night]
s.groupby("city").cm.mean().sort_values().plot.bar(rot=0, title="Night margin per order by city (Rs)")
plt.tight_layout(); plt.savefig("chart_city.png", dpi=150); plt.close()
w = pd.read_csv("data/weekly_lift.csv")
w.plot(x="week", y="lift_pct", marker="o", legend=False, title="Free delivery lift in night orders (%)")
plt.tight_layout(); plt.savefig("chart_lift.png", dpi=150); plt.close()

st = getSampleStyleSheet()
small = st["BodyText"].clone("small", fontSize=8, leading=10)

def pdf(src, out, charts=()):
    flow, rows = [], []
    def flush():
        if rows:
            n = len(rows[0])
            first = 30 if rows[0][0] == "#" else 480 / n
            widths = [first] + [(480 - first) / (n - 1)] * (n - 1)
            if rows[0][0] == "#":
                widths = [25, 200, 255]
            data = [[Paragraph(c.replace("`", ""), small) for c in r] for r in rows]
            flow.append(Table(data, colWidths=widths, style=[("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                                                             ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            flow.append(Spacer(1, 8))
            rows.clear()
    for line in open(src, encoding="utf-8").read().split("\n"):
        line = line.replace("&", "&amp;").replace("<", "&lt;")
        if line.startswith("|"):
            if not set(line) <= set("|- "):
                rows.append([c.strip() for c in line.strip("|").split("|")])
            continue
        flush()
        if not line.strip():
            continue
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        if line.startswith("## "):
            flow.append(Paragraph(line[3:], st["Heading2"]))
        elif line.startswith("# "):
            flow.append(Paragraph(line[2:], st["Title"]))
        else:
            flow.append(Paragraph(line, st["BodyText"]))
    flush()
    flow += [Image(c, width=400, height=300) for c in charts]
    SimpleDocTemplate(out).build(flow)

pdf("report.md", "report.pdf", ["chart_city.png", "chart_lift.png"])
pdf("cfo_memo.md", "cfo_memo.pdf")
