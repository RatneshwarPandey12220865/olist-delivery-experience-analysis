"""Load the Olist CSVs into SQLite, run every query in sql/, save the results.

Run:  python run_analysis.py
Needs the Olist CSV files in data/ (see README). Writes outputs/.
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = Path(__file__).parent
DATA, OUT = HERE / "data", HERE / "outputs"
TABLES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"


def load(con):
    for table, name in TABLES.items():
        pd.read_csv(DATA / name, encoding="utf-8-sig").to_sql(table, con, index=False, if_exists="replace")
    for table, col in [("orders", "customer_id"), ("order_items", "order_id"),
                       ("customers", "customer_id"), ("order_reviews", "order_id")]:
        con.execute(f"CREATE INDEX IF NOT EXISTS ix_{table} ON {table}({col})")


def run_queries(con):
    con.executescript((HERE / "sql" / "01_order_facts.sql").read_text(encoding="utf-8"))
    results = {}
    for path in sorted((HERE / "sql").glob("*.sql"))[1:]:
        results[path.stem] = pd.read_sql(path.read_text(encoding="utf-8"), con)
        results[path.stem].to_csv(OUT / f"{path.stem}.csv", index=False)
    return results


def style(ax, title, subtitle):
    ax.set_title(f"{title}\n", loc="left", fontsize=12.5, fontweight="bold", color=INK)
    ax.text(0, 1.03, subtitle, transform=ax.transAxes, color=MUTED, fontsize=9.5)
    ax.tick_params(length=0, colors=MUTED)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)


def charts(res):
    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 10})

    d = res["03_delay_vs_review"]
    fig, ax = plt.subplots(figsize=(8.5, 3.8), dpi=150)
    labels = d.delivery.str[3:]
    ax.barh(labels, d.pct_bad_reviews, height=0.5, color=BLUE)
    for y, v in enumerate(d.pct_bad_reviews):
        ax.text(v + 0.8, y, f"{v:.0f}%", va="center", color=INK)
    ax.invert_yaxis(); ax.set_xticks([])
    style(ax, "Bad reviews triple as soon as the promised date is missed", "Share of orders with a 1 or 2 star review")
    fig.tight_layout(); fig.savefig(OUT / "chart_delay_vs_review.png"); plt.close(fig)

    s = res["06_by_state"].head(10)
    fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=150)
    ax.barh(s.state, s.late_pct, height=0.55, color=BLUE)
    for y, v in enumerate(s.late_pct):
        ax.text(v + 0.3, y, f"{v:.0f}%", va="center", color=INK)
    ax.invert_yaxis(); ax.set_xticks([])
    style(ax, "The ten states with the highest late rate", "Share of delivered orders that arrived after the promised date")
    fig.tight_layout(); fig.savefig(OUT / "chart_states.png"); plt.close(fig)

    m = res["10_monthly_trend"]
    fig, ax = plt.subplots(figsize=(8.5, 3.6), dpi=150)
    ax.plot(m.month, m.late_pct, color=BLUE, lw=2)
    peak = m.late_pct.idxmax()
    ax.plot(peak, m.late_pct[peak], "o", ms=8, color=BLUE, mec="white", mew=2)
    ax.annotate(f"{m.month[peak]}: {m.late_pct[peak]:.0f}%", (peak, m.late_pct[peak]),
                xytext=(0, 8), textcoords="offset points", ha="center", color=INK)
    ax.set_xticks(range(0, len(m), 3), m.month[::3])
    ax.set_ylim(0, m.late_pct.max() * 1.2)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.grid(axis="y", color=GRID, lw=1)
    style(ax, "Late deliveries come in spikes, not as a steady problem", "Share of orders delivered late, by purchase month")
    fig.tight_layout(); fig.savefig(OUT / "chart_monthly.png"); plt.close(fig)


def workbook(con, res):
    """Excel file: raw order rows for pivoting, plus one sheet per query."""
    orders = pd.read_sql("""
        SELECT order_id, substr(purchased_at, 1, 7) AS month, state, category, seller_id,
               ROUND(item_value, 2) AS item_value, ROUND(delivery_days, 1) AS delivery_days, days_late,
               CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS delivery, is_late, review_score
        FROM order_facts ORDER BY purchased_at""", con)
    with pd.ExcelWriter(OUT / "delivery_analysis.xlsx", engine="openpyxl") as xw:
        for name, df in res.items():
            df.to_excel(xw, sheet_name=name, index=False)
        orders.to_excel(xw, sheet_name="orders", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "A2"
            for i, cell in enumerate(ws[1], start=1):
                cell.font = Font(bold=True)
                cell.fill = PatternFill("solid", fgColor="DCE9FA")
                longest = max(len(str(ws.cell(r, i).value or "")) for r in range(1, min(ws.max_row, 40) + 1))
                ws.column_dimensions[get_column_letter(i)].width = min(longest + 3, 45)


def main():
    OUT.mkdir(exist_ok=True)
    con = sqlite3.connect(HERE / "data" / "olist.db")
    load(con)
    res = run_queries(con)
    charts(res)
    workbook(con, res)
    con.close()
    for name, df in res.items():
        print(f"\n== {name}\n{df.head(12).to_string(index=False)}")


if __name__ == "__main__":
    main()
