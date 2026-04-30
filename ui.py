

import os
import sys
from datetime import date, datetime
from typing import Optional, List, Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich.rule import Rule
from rich.prompt import Prompt, Confirm, IntPrompt, FloatPrompt
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.live import Live
from rich.layout import Layout
from rich.padding import Padding
from rich.align import Align
from rich import box

from config import APP_NAME, APP_VERSION, THEME, ITEMS_PER_PAGE
from utils import (
    format_currency, format_percentage, format_date,
    make_progress_bar, colorize_ratio,
    validate_amount, validate_date, validate_name,
    month_name, shorten_text,
)

console = Console()



def print_banner():
    """Tampilkan banner aplikasi yang keren."""
    console.clear()
    banner = Text()
    banner.append("\n  ╔══════════════════════════════════════════╗\n", style="bold bright_cyan")
    banner.append("  ║  💎  ", style="bold bright_cyan")
    banner.append("SmartFinance Pro", style="bold bright_white")
    banner.append("  v" + APP_VERSION + "  💎  ║\n", style="bold bright_cyan")
    banner.append("  ║      Personal Finance Tracker & AI     ║\n", style="dim cyan")
    banner.append("  ╚══════════════════════════════════════════╝\n", style="bold bright_cyan")
    console.print(Align.center(banner))


def print_header(title: str, subtitle: str = ""):
    """Header section dengan styling."""
    console.print()
    console.print(Rule(f"[bold bright_cyan]{title}[/]", style="bright_cyan"))
    if subtitle:
        console.print(Align.center(f"[dim]{subtitle}[/]"))
    console.print()


def print_success(message: str):
    console.print(f"\n  [bold bright_green]✅  {message}[/]\n")


def print_error(message: str):
    console.print(f"\n  [bold bright_red]❌  {message}[/]\n")


def print_warning(message: str):
    console.print(f"\n  [bold bright_yellow]⚠️   {message}[/]\n")


def print_info(message: str):
    console.print(f"\n  [bold bright_cyan]ℹ️   {message}[/]\n")


def separator(char: str = "─", style: str = "dim"):
    console.print(Rule(style=style, characters=char))



def render_balance_cards(income: float, expense: float,
                         balance: float, currency: str) -> None:
    """3 kartu statistik utama di dashboard."""
    cards = [
        Panel(
            Align.center(
                Text.assemble(
                    ("💰 TOTAL PEMASUKAN\n", "bold dim green"),
                    (format_currency(income, currency), "bold bright_green"),
                )
            ),
            border_style="bright_green",
            expand=True,
        ),
        Panel(
            Align.center(
                Text.assemble(
                    ("💸 TOTAL PENGELUARAN\n", "bold dim red"),
                    (format_currency(expense, currency), "bold bright_red"),
                )
            ),
            border_style="bright_red",
            expand=True,
        ),
        Panel(
            Align.center(
                Text.assemble(
                    ("🏦 SALDO BERSIH\n", "bold dim cyan"),
                    (
                        format_currency(balance, currency),
                        "bold bright_green" if balance >= 0 else "bold bright_red",
                    ),
                )
            ),
            border_style="bright_cyan",
            expand=True,
        ),
    ]
    console.print(Columns(cards))


def render_account_cards(accounts: list, currency: str) -> None:
    """Kartu setiap rekening/akun."""
    cards = []
    for acc in accounts:
        color = "bright_green" if acc["balance"] >= 0 else "bright_red"
        cards.append(
            Panel(
                Align.center(
                    Text.assemble(
                        (f"{acc['icon']} {acc['name']}\n", "bold white"),
                        (acc["type"].upper() + "\n", "dim"),
                        (format_currency(acc["balance"], currency), f"bold {color}"),
                    )
                ),
                border_style="bright_blue",
                expand=True,
            )
        )
    if cards:
        console.print(Columns(cards))
    else:
        print_info("Belum ada akun yang dibuat.")


def render_net_worth_card(net_worth: dict, currency: str) -> None:
    table = Table(box=box.ROUNDED, border_style="bright_magenta", expand=False)
    table.add_column("Komponen", style="bold white")
    table.add_column("Nilai", justify="right")
    table.add_row(
        "💵 Aset Likuid",
        f"[bright_green]{format_currency(net_worth['liquid_assets'], currency)}[/]",
    )
    table.add_row(
        "🎯 Tabungan Goals",
        f"[bright_cyan]{format_currency(net_worth['savings_goals'], currency)}[/]",
    )
    table.add_section()
    table.add_row(
        "🌟 TOTAL NET WORTH",
        f"[bold bright_yellow]{format_currency(net_worth['net_worth'], currency)}[/]",
    )
    console.print(Panel(table, title="💎 Net Worth", border_style="bright_magenta"))



def render_transaction_table(transactions: list, currency: str,
                              title: str = "Transaksi") -> None:
    if not transactions:
        print_info("Tidak ada transaksi yang ditemukan.")
        return

    table = Table(
        title=f"[bold bright_cyan]{title}[/]",
        box=box.ROUNDED,
        border_style="bright_blue",
        header_style="bold bright_cyan",
        show_lines=True,
        expand=True,
    )
    table.add_column("#",    style="dim",          width=4,  justify="right")
    table.add_column("Tgl",  style="bright_white", width=14)
    table.add_column("Tipe", style="bold",         width=12)
    table.add_column("Kategori",                   width=22)
    table.add_column("Deskripsi",                  width=30)
    table.add_column("Akun",                       width=18)
    table.add_column("Jumlah", justify="right",    width=20)

    for tx in transactions:
        tipe_label = "⬆ Masuk"  if tx["type"] == "income" else "⬇ Keluar"
        tipe_color = "bright_green" if tx["type"] == "income" else "bright_red"
        amount_str = format_currency(tx["amount"], currency)
        amount_styled = f"[{tipe_color}]{amount_str}[/]"

        icon = tx.get("category_icon", "")
        cat_name = shorten_text(tx.get("category_name") or "—", 18)
        acc_name = shorten_text(tx.get("account_name")  or "—", 16)
        desc     = shorten_text(tx.get("description")   or "—", 28)

        table.add_row(
            str(tx["id"]),
            format_date(tx["date"]),
            f"[{tipe_color}]{tipe_label}[/]",
            f"{icon} {cat_name}",
            desc,
            acc_name,
            amount_styled,
        )

    console.print(table)


def render_recent_transactions(transactions: list, currency: str) -> None:
    """Tampilkan transaksi terbaru dalam format ringkas."""
    if not transactions:
        console.print(Panel(
            Align.center("[dim]Belum ada transaksi[/]"),
            title="📋 Transaksi Terbaru",
            border_style="dim"
        ))
        return

    content = Table(box=None, show_header=False, expand=True, padding=(0, 1))
    content.add_column("Icon", width=4)
    content.add_column("Info", ratio=2)
    content.add_column("Jumlah", justify="right", ratio=1)

    for tx in transactions:
        color = "bright_green" if tx["type"] == "income" else "bright_red"
        sign  = "+" if tx["type"] == "income" else "−"
        icon  = tx.get("category_icon", "📦")
        desc  = shorten_text(tx.get("description") or tx.get("category_name") or "—", 25)
        dt    = format_date(tx["date"])

        content.add_row(
            icon,
            f"[white]{desc}[/]\n[dim]{dt}[/]",
            f"[{color}]{sign}{format_currency(tx['amount'], currency)}[/]",
        )

    console.print(Panel(
        content,
        title="[bold]📋 Transaksi Terbaru[/]",
        border_style="bright_blue",
    ))



def render_budget_table(budgets: list, currency: str,
                        title: str = "Budget Bulan Ini") -> None:
    if not budgets:
        print_info("Belum ada budget yang diatur.")
        return

    table = Table(
        title=f"[bold bright_cyan]{title}[/]",
        box=box.ROUNDED,
        border_style="bright_magenta",
        header_style="bold bright_magenta",
        show_lines=True,
        expand=True,
    )
    table.add_column("ID",       width=4,  justify="right")
    table.add_column("Kategori", width=24)
    table.add_column("Budget",   width=20, justify="right")
    table.add_column("Terpakai", width=20, justify="right")
    table.add_column("Sisa",     width=20, justify="right")
    table.add_column("Progress", width=28)
    table.add_column("Status",   width=16)

    for b in budgets:
        spent    = b.get("spent", 0)
        budget   = b["amount"]
        sisa     = budget - spent
        ratio    = spent / budget if budget > 0 else 0
        progress = make_progress_bar(ratio, 18)
        color    = colorize_ratio(ratio)

        from config import BUDGET_STATUS, BUDGET_WARNING_THRESHOLD, BUDGET_DANGER_THRESHOLD
        from models import BudgetModel
        status_label, status_color = BudgetModel.get_status(spent, budget)

        table.add_row(
            str(b["id"]),
            f"{b.get('category_icon', '')} {b.get('category_name', '—')}",
            format_currency(budget, currency),
            f"[{color}]{format_currency(spent, currency)}[/]",
            f"[{'bright_green' if sisa >= 0 else 'bright_red'}]{format_currency(sisa, currency)}[/]",
            f"[{color}]{progress} {format_percentage(ratio * 100, 0)}[/]",
            f"[{status_color}]{status_label}[/]",
        )

    console.print(table)



def render_goals_table(goals: list, currency: str) -> None:
    if not goals:
        print_info("Belum ada savings goal.")
        return

    table = Table(
        title="[bold bright_cyan]🎯 Savings Goals[/]",
        box=box.ROUNDED,
        border_style="bright_cyan",
        header_style="bold bright_cyan",
        show_lines=True,
        expand=True,
    )
    table.add_column("ID",       width=4,  justify="right")
    table.add_column("Goal",     width=26)
    table.add_column("Target",   width=20, justify="right")
    table.add_column("Terkumpul",width=20, justify="right")
    table.add_column("Progress", width=28)
    table.add_column("Deadline", width=14)
    table.add_column("Status",   width=14)

    from models import GoalModel
    for goal in goals:
        pct      = GoalModel.progress_percent(goal)
        ratio    = pct / 100
        progress = make_progress_bar(ratio, 18)
        color    = colorize_ratio(ratio)
        days_rem = GoalModel.days_remaining(goal)

        if goal["status"] == "achieved":
            status_str = "[bold bright_green]🏆 Tercapai[/]"
        elif goal["status"] == "cancelled":
            status_str = "[dim red]❌ Dibatalkan[/]"
        else:
            status_str = "[bright_cyan]🔄 Aktif[/]"

        deadline_str = format_date(goal["deadline"]) if goal.get("deadline") else "Tidak ada"
        if days_rem is not None:
            deadline_str += f"\n[dim]({days_rem} hari)[/]"

        table.add_row(
            str(goal["id"]),
            f"{goal['icon']} {goal['name']}",
            format_currency(goal["target_amount"], currency),
            f"[{color}]{format_currency(goal['current_amount'], currency)}[/]",
            f"[{color}]{progress} {format_percentage(pct, 0)}[/]",
            deadline_str,
            status_str,
        )

    console.print(table)



def render_category_table(categories: list, title: str = "Kategori") -> None:
    if not categories:
        print_info("Tidak ada kategori.")
        return

    table = Table(
        title=f"[bold]{title}[/]",
        box=box.SIMPLE_HEAVY,
        header_style="bold bright_white",
        expand=False,
    )
    table.add_column("ID",   width=4,  justify="right")
    table.add_column("Icon", width=6)
    table.add_column("Nama", width=28)
    table.add_column("Tipe", width=14)
    table.add_column("Default", width=10)

    for cat in categories:
        tipe_color = "bright_green" if cat["type"] == "income" else "bright_red"
        tipe_label = "💰 Masuk" if cat["type"] == "income" else "💸 Keluar"
        default = "✅" if cat["is_default"] else "—"
        table.add_row(
            str(cat["id"]),
            cat["icon"],
            cat["name"],
            f"[{tipe_color}]{tipe_label}[/]",
            default,
        )

    console.print(table)



def show_menu(title: str, options: list, back_label: str = "🔙 Kembali") -> int:
    """
    Tampilkan menu bernomor dan minta input pilihan.
    Returns: index pilihan (0-based), atau -1 untuk back/quit.
    """
    console.print()
    panel_content = Text()
    for i, opt in enumerate(options, 1):
        panel_content.append(f"  [{i}] ", style="bold bright_cyan")
        panel_content.append(f"{opt}\n", style="bright_white")
    panel_content.append(f"\n  [0] ", style="bold dim")
    panel_content.append(f"{back_label}\n", style="dim")

    console.print(Panel(
        panel_content,
        title=f"[bold bright_cyan]{title}[/]",
        border_style="bright_cyan",
        expand=False,
    ))

    while True:
        try:
            choice = Prompt.ask(
                "  [bold bright_cyan]Pilih menu[/]",
                default="0"
            )
            idx = int(choice)
            if idx == 0:
                return -1
            if 1 <= idx <= len(options):
                return idx - 1
            print_error(f"Pilihan harus antara 0 dan {len(options)}.")
        except (ValueError, KeyboardInterrupt):
            print_warning("Input tidak valid, coba lagi.")


def prompt_text(label: str, default: str = "", required: bool = True,
                password: bool = False) -> str:
    """Prompt input teks dengan validasi."""
    while True:
        try:
            value = Prompt.ask(
                f"  [bold]{label}[/]",
                default=default,
                password=password
            )
            if required and not value.strip():
                print_error("Field ini tidak boleh kosong.")
                continue
            return value
        except KeyboardInterrupt:
            return default


def prompt_amount(label: str = "Jumlah") -> Optional[float]:
    """Prompt jumlah uang dengan validasi dan shorthand."""
    while True:
        raw = Prompt.ask(
            f"  [bold]{label}[/] [dim](contoh: 50000, 1.5jt, 500k)[/]"
        )
        if raw.strip().lower() in ("q", "batal", "cancel", "exit"):
            return None
        valid, amount, err = validate_amount(raw)
        if valid:
            return amount
        print_error(err)


def prompt_date(label: str = "Tanggal", default_today: bool = True) -> Optional[str]:
    """Prompt tanggal dengan berbagai format yang didukung."""
    default = "today" if default_today else ""
    while True:
        raw = Prompt.ask(
            f"  [bold]{label}[/] [dim](YYYY-MM-DD / DD-MM-YYYY / today)[/]",
            default=default,
        )
        if raw.strip().lower() in ("q", "batal"):
            return None
        valid, parsed, err = validate_date(raw)
        if valid:
            from config import DATE_FORMAT
            return parsed.strftime(DATE_FORMAT)
        print_error(err)


def prompt_choice_from_list(label: str, items: list,
                             display_fn=None) -> Optional[int]:
    """
    Tampilkan daftar item dan minta pilihan.
    Returns: index item yang dipilih atau None.
    """
    if not items:
        print_info("Tidak ada item yang tersedia.")
        return None

    for i, item in enumerate(items, 1):
        display = display_fn(item) if display_fn else str(item)
        console.print(f"  [bright_cyan][{i:2d}][/] {display}")

    console.print()
    while True:
        raw = Prompt.ask(
            f"  [bold]{label}[/] [dim](0 = batal)[/]"
        )
        try:
            idx = int(raw)
            if idx == 0:
                return None
            if 1 <= idx <= len(items):
                return idx - 1
            print_error(f"Pilih antara 1-{len(items)} atau 0 untuk batal.")
        except ValueError:
            print_error("Masukkan nomor yang valid.")


def prompt_confirm(label: str, default: bool = False) -> bool:
    try:
        return Confirm.ask(f"  [bold]{label}[/]", default=default)
    except KeyboardInterrupt:
        return False



def paginate(items: list, render_fn, items_per_page: int = ITEMS_PER_PAGE,
             title: str = "Data", **render_kwargs) -> None:
    """
    Tampilkan items secara paginated.
    render_fn dipanggil dengan (page_items, **render_kwargs).
    """
    total     = len(items)
    total_pages = max(1, (total + items_per_page - 1) // items_per_page)
    page      = 0

    while True:
        start = page * items_per_page
        end   = min(start + items_per_page, total)
        page_items = items[start:end]

        console.clear()
        print_header(title, f"Halaman {page + 1} dari {total_pages} ({total} item)")
        render_fn(page_items, **render_kwargs)

        console.print(f"\n  [dim]{'◀ [P] Prev  ' if page > 0 else ''}",
                      end="")
        console.print(f"{'[N] Next ▶  ' if page < total_pages - 1 else ''}",
                      end="")
        console.print("[Q] Keluar[/dim]")

        key = Prompt.ask("  Navigasi", default="q").strip().lower()
        if key == "n" and page < total_pages - 1:
            page += 1
        elif key == "p" and page > 0:
            page -= 1
        elif key == "q":
            break



def with_spinner(label: str):
    """Decorator / context manager untuk spinner loading."""
    from contextlib import contextmanager

    @contextmanager
    def _spinner():
        with Progress(
            SpinnerColumn(spinner_name="dots", style="bright_cyan"),
            TextColumn(f"[bright_cyan]{label}...[/]"),
            transient=True,
            console=console,
        ) as progress:
            progress.add_task("", total=None)
            yield

    return _spinner()
