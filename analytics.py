
import os
import calendar
from datetime import date, datetime
from typing import Optional

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.ticker import FuncFormatter

from config import (
    CHART_STYLE, CHART_FIGSIZE, CHART_DPI, CHART_COLORS,
    EXPORT_DIR, DATE_FORMAT
)
from models import TransactionModel, ReportModel, BudgetModel
from utils import format_currency, month_name, get_month_range, get_year_range

plt.style.use(CHART_STYLE)
FONT = {"family": "DejaVu Sans", "size": 10}
plt.rc("font", **FONT)
plt.rc("axes", titlesize=13, labelsize=11)
plt.rc("xtick", labelsize=9)
plt.rc("ytick", labelsize=9)


def _idr_formatter(value: float, pos) -> str:
    if value >= 1_000_000:
        return f"Rp {value/1_000_000:.1f}Jt"
    elif value >= 1_000:
        return f"Rp {value/1_000:.0f}K"
    return f"Rp {value:.0f}"


idr_fmt = FuncFormatter(_idr_formatter)


def _save_chart(fig: plt.Figure, filename: str) -> str:
    """Simpan chart ke folder exports dan return path."""
    filepath = str(EXPORT_DIR / filename)
    fig.tight_layout()
    fig.savefig(filepath, dpi=CHART_DPI, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)
    return filepath



def chart_expense_by_category(year: int, month: int,
                               currency: str = "IDR") -> Optional[str]:
    """Pie chart pengeluaran berdasarkan kategori bulan tertentu."""
    date_from, date_to = get_month_range(year, month)
    data = TransactionModel.sum_by_category("expense", date_from, date_to)

    data = [d for d in data if d["total"] > 0]
    if not data:
        return None

    labels = [f"{d['icon']} {d['name']}" for d in data]
    sizes  = [d["total"] for d in data]
    colors = CHART_COLORS[:len(data)]

    fig, (ax_pie, ax_bar) = plt.subplots(1, 2, figsize=(14, 6),
                                          facecolor="#1A1A2E")
    fig.suptitle(
        f"📊 Pengeluaran per Kategori — {month_name(month)} {year}",
        color="white", fontsize=14, fontweight="bold", y=1.02
    )

    wedges, texts, autotexts = ax_pie.pie(
        sizes, labels=None, autopct="%1.1f%%",
        colors=colors, startangle=140,
        pctdistance=0.75,
        wedgeprops={"edgecolor": "#1A1A2E", "linewidth": 2},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(9)

    ax_pie.set_facecolor("#1A1A2E")
    ax_pie.legend(
        wedges, labels,
        loc="lower center",
        bbox_to_anchor=(0.5, -0.25),
        ncol=2, fontsize=8,
        labelcolor="white",
        facecolor="#16213E",
        edgecolor="#4ECDC4",
    )
    ax_pie.set_title("Distribusi", color="white", fontsize=11)

    ax_bar.set_facecolor("#16213E")
    sorted_data = sorted(zip(labels, sizes, colors), key=lambda x: x[1], reverse=True)
    bar_labels, bar_sizes, bar_colors = zip(*sorted_data)

    bars = ax_bar.barh(range(len(bar_labels)), bar_sizes,
                       color=bar_colors, edgecolor="#1A1A2E", height=0.6)
    ax_bar.set_yticks(range(len(bar_labels)))
    ax_bar.set_yticklabels(bar_labels, color="white", fontsize=9)
    ax_bar.xaxis.set_major_formatter(idr_fmt)
    ax_bar.tick_params(axis="x", colors="white")
    ax_bar.set_title("Peringkat Pengeluaran", color="white", fontsize=11)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_color("#444")
    ax_bar.spines["bottom"].set_color("#444")

    for bar, size in zip(bars, bar_sizes):
        ax_bar.text(
            bar.get_width() * 1.01, bar.get_y() + bar.get_height() / 2,
            format_currency(size, currency),
            va="center", ha="left", color="white", fontsize=8
        )

    fname = f"expense_category_{year}_{month:02d}.png"
    return _save_chart(fig, fname)



def chart_monthly_trend(year: int, currency: str = "IDR") -> Optional[str]:
    """Bar chart tren income vs expense sepanjang tahun."""
    months = list(range(1, 13))
    month_labels = [month_name(m)[:3] for m in months]

    income_data  = {int(r["month"]): r["total"]
                    for r in TransactionModel.monthly_trend(year, "income")}
    expense_data = {int(r["month"]): r["total"]
                    for r in TransactionModel.monthly_trend(year, "expense")}

    incomes  = [income_data.get(m, 0)  for m in months]
    expenses = [expense_data.get(m, 0) for m in months]
    nets     = [i - e for i, e in zip(incomes, expenses)]

    if not any(incomes) and not any(expenses):
        return None

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 9), facecolor="#1A1A2E")
    fig.suptitle(
        f"📈 Tren Keuangan Bulanan — Tahun {year}",
        color="white", fontsize=14, fontweight="bold"
    )

    x = range(len(months))
    width = 0.35

    ax1.set_facecolor("#16213E")
    bars_in  = ax1.bar([xi - width/2 for xi in x], incomes,
                        width, label="💰 Pemasukan", color="#2ECC71", alpha=0.85)
    bars_out = ax1.bar([xi + width/2 for xi in x], expenses,
                        width, label="💸 Pengeluaran", color="#E74C3C", alpha=0.85)

    ax1.set_xticks(list(x))
    ax1.set_xticklabels(month_labels, color="white")
    ax1.yaxis.set_major_formatter(idr_fmt)
    ax1.tick_params(axis="y", colors="white")
    ax1.set_title("Income vs Pengeluaran per Bulan", color="white", fontsize=11)
    ax1.legend(labelcolor="white", facecolor="#1A1A2E", edgecolor="#4ECDC4")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_color("#444")
    ax1.spines["bottom"].set_color("#444")

    ax2.set_facecolor("#16213E")
    colors_net = ["#2ECC71" if n >= 0 else "#E74C3C" for n in nets]
    ax2.bar(list(x), nets, color=colors_net, alpha=0.75)
    ax2.plot(list(x), nets, color="#00D4FF", linewidth=2.5, marker="o",
             markersize=6, markerfacecolor="white")
    ax2.axhline(0, color="#666", linewidth=1, linestyle="--")
    ax2.fill_between(list(x), nets, 0,
                     where=[n >= 0 for n in nets],
                     color="#2ECC71", alpha=0.15)
    ax2.fill_between(list(x), nets, 0,
                     where=[n < 0 for n in nets],
                     color="#E74C3C", alpha=0.15)

    ax2.set_xticks(list(x))
    ax2.set_xticklabels(month_labels, color="white")
    ax2.yaxis.set_major_formatter(idr_fmt)
    ax2.tick_params(axis="y", colors="white")
    ax2.set_title("Net Savings per Bulan", color="white", fontsize=11)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_color("#444")
    ax2.spines["bottom"].set_color("#444")

    fname = f"monthly_trend_{year}.png"
    return _save_chart(fig, fname)



def chart_budget_vs_actual(year: int, month: int,
                            currency: str = "IDR") -> Optional[str]:
    """Chart perbandingan budget vs pengeluaran aktual."""
    budgets = BudgetModel.get_all_for_month(year, month)
    budgets = [b for b in budgets if b["amount"] > 0]

    if not budgets:
        return None

    categories = [f"{b.get('category_icon','')} {b['category_name']}" for b in budgets]
    budgeted   = [b["amount"] for b in budgets]
    spent      = [b.get("spent", 0) for b in budgets]

    fig, ax = plt.subplots(figsize=(12, max(5, len(categories) * 0.8 + 2)),
                            facecolor="#1A1A2E")
    ax.set_facecolor("#16213E")
    fig.suptitle(
        f"💰 Budget vs Realisasi — {month_name(month)} {year}",
        color="white", fontsize=14, fontweight="bold"
    )

    y = range(len(categories))
    height = 0.35

    bars_b = ax.barh([yi + height/2 for yi in y], budgeted,
                      height, label="Budget",    color="#4ECDC4", alpha=0.8)
    bars_s = ax.barh([yi - height/2 for yi in y], spent,
                      height, label="Terpakai",
                      color=["#E74C3C" if s > b else "#2ECC71"
                             for s, b in zip(spent, budgeted)],
                      alpha=0.85)

    ax.set_yticks(list(y))
    ax.set_yticklabels(categories, color="white", fontsize=9)
    ax.xaxis.set_major_formatter(idr_fmt)
    ax.tick_params(axis="x", colors="white")
    ax.legend(labelcolor="white", facecolor="#1A1A2E", edgecolor="#4ECDC4")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#444")
    ax.spines["bottom"].set_color("#444")

    for bar, b_val, s_val in zip(bars_s, budgeted, spent):
        pct = (s_val / b_val * 100) if b_val > 0 else 0
        color = "bright_red" if pct > 100 else "white"
        ax.text(
            bar.get_width() + max(budgeted) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{pct:.0f}%",
            va="center", ha="left", color="white", fontsize=8
        )

    fname = f"budget_vs_actual_{year}_{month:02d}.png"
    return _save_chart(fig, fname)



def chart_income_vs_expense(year: int, month: int,
                             currency: str = "IDR") -> Optional[str]:
    """Donut chart perbandingan total income vs expense."""
    date_from, date_to = get_month_range(year, month)
    income  = TransactionModel.sum_by_type("income",  date_from, date_to)
    expense = TransactionModel.sum_by_type("expense", date_from, date_to)

    if income == 0 and expense == 0:
        return None

    fig, ax = plt.subplots(figsize=(8, 6), facecolor="#1A1A2E")
    ax.set_facecolor("#1A1A2E")
    fig.suptitle(
        f"⚖️ Income vs Pengeluaran — {month_name(month)} {year}",
        color="white", fontsize=14, fontweight="bold"
    )

    values = [income, expense]
    labels = [
        f"Pemasukan\n{format_currency(income, currency)}",
        f"Pengeluaran\n{format_currency(expense, currency)}",
    ]
    colors = ["#2ECC71", "#E74C3C"]

    wedges, texts, autotexts = ax.pie(
        values, labels=None, autopct="%1.1f%%",
        colors=colors, startangle=90,
        pctdistance=0.75,
        wedgeprops={"edgecolor": "#1A1A2E", "linewidth": 3, "width": 0.5},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(11)
        at.set_fontweight("bold")

    net = income - expense
    net_color = "#2ECC71" if net >= 0 else "#E74C3C"
    ax.text(0, 0.08, "Net", ha="center", va="center",
            color="white", fontsize=10)
    ax.text(0, -0.12, format_currency(net, currency),
            ha="center", va="center", color=net_color,
            fontsize=11, fontweight="bold")

    patches = [mpatches.Patch(color=c, label=l)
               for c, l in zip(colors, labels)]
    ax.legend(handles=patches, loc="lower center",
               bbox_to_anchor=(0.5, -0.15), ncol=2,
               labelcolor="white", facecolor="#16213E",
               edgecolor="#4ECDC4", fontsize=9)

    fname = f"income_vs_expense_{year}_{month:02d}.png"
    return _save_chart(fig, fname)



class InsightEngine:
    """
    Menganalisis data keuangan dan menghasilkan insights teks
    yang actionable untuk pengguna.
    """

    @staticmethod
    def generate_monthly_insights(year: int, month: int,
                                   currency: str = "IDR") -> list:
        """Return list of (emoji, insight_text, style) tuples."""
        from models import BudgetModel, GoalModel
        insights = []

        date_from, date_to = get_month_range(year, month)
        income  = TransactionModel.sum_by_type("income",  date_from, date_to)
        expense = TransactionModel.sum_by_type("expense", date_from, date_to)
        net     = income - expense

        if income > 0:
            rate = (net / income) * 100
            if rate >= 30:
                insights.append(("🏆", f"Savings rate {rate:.1f}% — LUAR BIASA! Pertahankan!", "bright_green"))
            elif rate >= 20:
                insights.append(("✅", f"Savings rate {rate:.1f}% — Bagus! Target ideal 30%.", "bright_green"))
            elif rate >= 10:
                insights.append(("⚠️ ", f"Savings rate {rate:.1f}% — Bisa ditingkatkan.", "bright_yellow"))
            elif rate >= 0:
                insights.append(("🔴", f"Savings rate {rate:.1f}% — Terlalu rendah, cek pengeluaran.", "bright_red"))
            else:
                insights.append(("💀", f"Pengeluaran melebihi income! Defisit {format_currency(-net, currency)}.", "red"))

        cat_data = TransactionModel.sum_by_category("expense", date_from, date_to)
        cat_data = [d for d in cat_data if d["total"] > 0]
        if cat_data:
            top = cat_data[0]
            pct = top["total"] / expense * 100 if expense > 0 else 0
            insights.append(("📊", f"Kategori terbesar: {top['icon']} {top['name']} "
                                   f"({pct:.0f}% dari total pengeluaran).", "bright_cyan"))

        budgets = BudgetModel.get_all_for_month(year, month)
        over_budget = [b for b in budgets if b.get("spent", 0) > b["amount"]]
        if over_budget:
            names = ", ".join(b.get("category_name", "") for b in over_budget[:3])
            insights.append(("⚠️ ", f"Budget terlampaui: {names}.", "bright_yellow"))
        elif budgets:
            insights.append(("✅", "Semua budget masih dalam batas aman.", "bright_green"))

        tx_count = TransactionModel.count(date_from=date_from, date_to=date_to)
        if tx_count == 0:
            insights.append(("ℹ️ ", "Belum ada transaksi bulan ini.", "dim"))
        else:
            avg = expense / tx_count if tx_count > 0 else 0
            insights.append(("📈", f"Total {tx_count} transaksi. "
                                   f"Rata-rata per transaksi: {format_currency(avg, currency)}.", "bright_white"))

        goals = GoalModel.get_all("active")
        if goals:
            near_deadline = []
            for g in goals:
                days = GoalModel.days_remaining(g)
                if days is not None and days <= 30 and days >= 0:
                    near_deadline.append(g["name"])
            if near_deadline:
                insights.append(("⏰", f"Goals mendekati deadline: {', '.join(near_deadline)}.", "bright_yellow"))

        return insights

    @staticmethod
    def generate_spending_tips(expense_data: list) -> list:
        """Tips penghematan berdasarkan pola pengeluaran."""
        tips = []
        category_tips = {
            "Makanan & Minuman": "Coba meal prep untuk hemat biaya makan.",
            "Hiburan":           "Pertimbangkan langganan streaming bersama untuk hemat.",
            "Belanja":           "Buat daftar belanja sebelum ke toko.",
            "Transportasi":      "Gunakan transportasi umum atau carpooling.",
            "Tagihan & Utilitas":"Matikan perangkat yang tidak digunakan.",
        }
        for data in expense_data[:3]:
            cat_name = data.get("name", "")
            if cat_name in category_tips:
                tips.append(("💡", category_tips[cat_name], "bright_yellow"))

        if not tips:
            tips.append(("💡", "Catat semua pengeluaran untuk memahami pola keuanganmu.", "bright_yellow"))

        return tips
