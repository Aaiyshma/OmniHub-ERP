"""
OmniHub - reports.py
=====================
Visual Dashboard — 4 matplotlib charts:
  1. Sales Trend       — Line graph (last 30 days)
  2. Profit vs Loss    — Grouped bar chart (monthly)
  3. Revenue by Type   — Pie + horizontal bar
  4. Cash Flow         — Operating flows + cheque schedule
"""

import os
import matplotlib
matplotlib.use("Agg")   # non-interactive backend (safe for all environments)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import numpy as np
from datetime import datetime

COLORS = {
    "primary":  "#2563EB",
    "success":  "#16A34A",
    "danger":   "#DC2626",
    "warning":  "#D97706",
    "purple":   "#7C3AED",
    "teal":     "#0D9488",
    "bg":       "#F8FAFC",
    "grid":     "#E2E8F0",
}
PIE_PALETTE = ["#2563EB", "#16A34A", "#D97706", "#7C3AED", "#0D9488", "#DC2626"]


def _style():
    plt.rcParams.update({
        "figure.facecolor": COLORS["bg"],
        "axes.facecolor":   "#FFFFFF",
        "axes.edgecolor":   COLORS["grid"],
        "axes.labelcolor":  "#1E293B",
        "axes.titlesize":   12,
        "axes.titleweight": "bold",
        "axes.labelsize":   10,
        "xtick.labelsize":  8,
        "ytick.labelsize":  8,
        "xtick.color":      "#64748B",
        "ytick.color":      "#64748B",
        "grid.color":       COLORS["grid"],
        "grid.linestyle":   "--",
        "grid.alpha":       0.7,
    })


def _pkr(v, _=None):
    return f"{v:,.0f}"


# ── 1. Sales Trend ────────────────────────────────────────────────────────
def plot_sales_trend(daily_df: pd.DataFrame, save_path: str = None):
    _style()
    fig, ax = plt.subplots(figsize=(12, 5))
    if daily_df.empty:
        ax.text(0.5, 0.5, "No sales data available yet.",
                ha="center", va="center", fontsize=13, color="#64748B")
    else:
        days    = daily_df["day"]
        revenue = daily_df["revenue"]
        ax.fill_between(days, revenue, alpha=0.12, color=COLORS["primary"])
        ax.plot(days, revenue, color=COLORS["primary"], linewidth=2.5,
                marker="o", markersize=5, markerfacecolor="white",
                markeredgewidth=2, markeredgecolor=COLORS["primary"])
        if len(revenue) >= 3:
            ma = revenue.rolling(3, min_periods=1).mean()
            ax.plot(days, ma, color=COLORS["warning"], linewidth=1.5,
                    linestyle="--", alpha=0.8, label="3-Day Moving Avg")
            ax.legend(fontsize=9)
        peak_idx = revenue.idxmax()
        ax.annotate(
            f"Peak: {revenue[peak_idx]:,.0f}",
            xy=(days.iloc[peak_idx], revenue[peak_idx]),
            xytext=(10, 20), textcoords="offset points",
            fontsize=8, color=COLORS["success"],
            arrowprops=dict(arrowstyle="->", color=COLORS["success"]),
        )
        ax.yaxis.set_major_formatter(plt.FuncFormatter(_pkr))
        plt.xticks(rotation=35, ha="right")
        ax.grid(True, axis="y")
    ax.set_title("Sales Trend — Last 30 Days")
    ax.set_xlabel("Date")
    ax.set_ylabel("Revenue")
    plt.tight_layout()
    _output(fig, save_path, "sales_trend")


# ── 2. Profit vs Loss ─────────────────────────────────────────────────────
def plot_profit_vs_loss(pl_df: pd.DataFrame, save_path: str = None):
    _style()
    fig, ax = plt.subplots(figsize=(12, 5))
    if pl_df.empty:
        ax.text(0.5, 0.5, "No P&L data available yet.",
                ha="center", va="center", fontsize=13, color="#64748B")
    else:
        months = pl_df["month"].astype(str)
        x      = np.arange(len(months))
        w      = 0.28
        ax.bar(x - w, pl_df["Revenue"],     w, label="Revenue",     color=COLORS["primary"])
        ax.bar(x,     pl_df["GrossProfit"], w, label="Gross Profit", color=COLORS["success"])
        net_colors = [COLORS["success"] if v >= 0 else COLORS["danger"]
                      for v in pl_df["NetIncome"]]
        ax.bar(x + w, pl_df["NetIncome"],   w, label="Net Income",   color=net_colors)
        ax.axhline(0, color=COLORS["danger"], linewidth=0.8, linestyle="--", alpha=0.5)
        ax.set_xticks(x)
        ax.set_xticklabels(months, rotation=30, ha="right")
        ax.yaxis.set_major_formatter(plt.FuncFormatter(_pkr))
        ax.legend(fontsize=9)
        ax.grid(True, axis="y")
    ax.set_title("Profit vs Loss — Monthly Comparison")
    ax.set_xlabel("Month")
    ax.set_ylabel("Amount")
    plt.tight_layout()
    _output(fig, save_path, "profit_vs_loss")


# ── 3. Revenue Composition ────────────────────────────────────────────────
def plot_revenue_composition(revenue_by_type: pd.Series, save_path: str = None):
    _style()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6))
    fig.suptitle("Revenue Composition by Transaction Type",
                 fontsize=13, fontweight="bold", color="#1E293B")
    if revenue_by_type.empty:
        for ax in [ax1, ax2]:
            ax.text(0.5, 0.5, "No data yet.", ha="center", va="center",
                    fontsize=12, color="#64748B")
    else:
        labels = revenue_by_type.index.tolist()
        values = revenue_by_type.values
        colors = PIE_PALETTE[:len(labels)]
        wedges, _, autotexts = ax1.pie(
            values, labels=None, colors=colors,
            autopct="%1.1f%%", startangle=140, pctdistance=0.82,
            wedgeprops={"linewidth": 2, "edgecolor": "white"},
        )
        for at in autotexts:
            at.set_fontsize(9)
            at.set_fontweight("bold")
        ax1.legend(wedges, labels, loc="lower center",
                   bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=9)
        ax1.set_title("Revenue Share")
        bars = ax2.barh(labels, values, color=colors, height=0.55,
                        edgecolor="white", linewidth=1.5)
        for bar, v in zip(bars, values):
            ax2.text(bar.get_width() + max(values) * 0.01,
                     bar.get_y() + bar.get_height() / 2,
                     f"{v:,.0f}", va="center", fontsize=8)
        ax2.set_xlabel("Total Revenue")
        ax2.set_title("Revenue by Type")
        ax2.grid(True, axis="x")
        ax2.xaxis.set_major_formatter(plt.FuncFormatter(_pkr))
    plt.tight_layout()
    _output(fig, save_path, "revenue_composition")


# ── 4. Cash Flow ──────────────────────────────────────────────────────────
def plot_cash_flow(ops_df: pd.DataFrame, cheque_df: pd.DataFrame,
                   save_path: str = None):
    _style()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8),
                                   gridspec_kw={"height_ratios": [2, 1]})
    fig.suptitle("Cash Flow Statement & Cheque Forecast",
                 fontsize=13, fontweight="bold", color="#1E293B")

    # Operating flows
    if not ops_df.empty and "cash_in" in ops_df.columns:
        x = range(len(ops_df))
        ax1.bar(x, ops_df["cash_in"],
                label="Cash In",  color=COLORS["success"], alpha=0.85, width=0.4)
        ax1.bar([i + 0.4 for i in x], ops_df["cash_out"],
                label="Cash Out", color=COLORS["danger"],  alpha=0.85, width=0.4)
        ax1b = ax1.twinx()
        cumnet = ops_df["net"].cumsum()
        ax1b.plot(x, cumnet, color=COLORS["primary"], linewidth=2,
                  marker="D", markersize=4, label="Cumulative Net")
        ax1b.set_ylabel("Cumulative Net", color=COLORS["primary"])
        ax1b.yaxis.set_major_formatter(plt.FuncFormatter(_pkr))
        ax1.set_xticks(list(x))
        ax1.set_xticklabels([str(d) for d in ops_df["date"]], rotation=35, ha="right")
        ax1.legend(loc="upper left", fontsize=9)
        ax1.grid(True, axis="y")
    else:
        ax1.text(0.5, 0.5, "No operating cash data yet.",
                 ha="center", va="center", fontsize=12, color="#64748B")
    ax1.set_title("Daily Operating Cash Flows")
    ax1.set_ylabel("Amount")
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(_pkr))

    # Cheque schedule
    if not cheque_df.empty:
        cheque_df = cheque_df.sort_values("date")
        bar_colors = [COLORS["success"] if a > 0 else COLORS["danger"]
                      for a in cheque_df["amount"]]
        ax2.bar(range(len(cheque_df)), cheque_df["amount"],
                color=bar_colors, width=0.5, edgecolor="white")
        ax2.set_xticks(range(len(cheque_df)))
        ax2.set_xticklabels(
            [f"{r['label']}\n({r['date']})" for _, r in cheque_df.iterrows()],
            rotation=30, ha="right", fontsize=7
        )
        ax2.axhline(0, color="#94A3B8", linewidth=1)
        green = mpatches.Patch(color=COLORS["success"], label="Receivable")
        red   = mpatches.Patch(color=COLORS["danger"],  label="Payable")
        ax2.legend(handles=[green, red], fontsize=9)
        ax2.yaxis.set_major_formatter(plt.FuncFormatter(_pkr))
    else:
        ax2.text(0.5, 0.5, "No cheques on record.",
                 ha="center", va="center", fontsize=12, color="#64748B")
    ax2.set_title("Cheque Clearing Schedule")
    ax2.set_ylabel("Amount")
    ax2.grid(True, axis="y")

    plt.tight_layout()
    _output(fig, save_path, "cash_flow")


# ── Dashboard (all 4) ─────────────────────────────────────────────────────
def generate_dashboard(ledger, inventory, output_dir: str = "reports"):
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    print("\n  Generating OmniHub Dashboard Reports...")
    plot_sales_trend(       ledger.daily_revenue(30),     save_path=os.path.join(output_dir, f"1_sales_trend_{ts}.png"))
    plot_profit_vs_loss(    ledger.profit_and_loss(),     save_path=os.path.join(output_dir, f"2_profit_loss_{ts}.png"))
    plot_revenue_composition(ledger.revenue_by_type(),   save_path=os.path.join(output_dir, f"3_revenue_mix_{ts}.png"))
    ops_df, cheque_df = ledger.cash_flow()
    plot_cash_flow(ops_df, cheque_df,                    save_path=os.path.join(output_dir, f"4_cash_flow_{ts}.png"))
    print(f"  All charts saved to '{output_dir}/' folder.")


# ── helper ────────────────────────────────────────────────────────────────
def _output(fig, save_path, name):
    if save_path:
        fig.savefig(str(save_path), dpi=150, bbox_inches="tight",
                    facecolor=fig.get_facecolor())
        print(f"    Saved: {save_path}")
    else:
        plt.show()
    plt.close(fig)
