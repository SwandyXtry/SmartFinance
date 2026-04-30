
import sys
import os
from datetime import date, datetime

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box

from config import (
    APP_NAME, APP_VERSION, DEFAULT_CURRENCY, DATE_FORMAT,
    DISPLAY_DATE_FMT, TRANSACTION_TYPE_LABELS, EXPORT_DIR,
)
from database import db
from models import (
    CategoryModel, AccountModel, TransactionModel,
    BudgetModel, GoalModel, ReportModel,
)
from ui import (
    console, print_banner, print_header, print_success,
    print_error, print_warning, print_info, separator,
    render_balance_cards, render_account_cards, render_net_worth_card,
    render_transaction_table, render_recent_transactions,
    render_budget_table, render_goals_table, render_category_table,
    show_menu, prompt_text, prompt_amount, prompt_date,
    prompt_choice_from_list, prompt_confirm, with_spinner,
)
from utils import (
    format_currency, format_date, month_name,
    get_month_range, get_year_range, get_last_n_days,
    generate_export_filename, clear_screen,
)
from analytics import (
    chart_expense_by_category, chart_monthly_trend,
    chart_budget_vs_actual, chart_income_vs_expense,
    InsightEngine,
)


def show_dashboard():
    """Tampilkan dashboard utama dengan ringkasan keuangan."""
    console.clear()
    print_banner()

    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    username = db.get_setting("username", "User")
    today = date.today()
    year, month = today.year, today.month
    date_from, date_to = get_month_range(year, month)

    hour = datetime.now().hour
    if hour < 12:
        greeting = "Selamat Pagi"
    elif hour < 17:
        greeting = "Selamat Siang"
    else:
        greeting = "Selamat Malam"

    console.print(Align.center(
        f"[bold bright_white]👋 {greeting}, {username}![/]  "
        f"[dim]{today.strftime(DISPLAY_DATE_FMT)}[/]"
    ))
    console.print()

    income = TransactionModel.sum_by_type("income", date_from, date_to)
    expense = TransactionModel.sum_by_type("expense", date_from, date_to)
    balance = income - expense
    render_balance_cards(income, expense, balance, currency)
    console.print()

    accounts = AccountModel.get_all()
    render_account_cards(accounts, currency)
    console.print()

    recent = TransactionModel.recent(5)
    render_recent_transactions(recent, currency)
    console.print()

    insights = InsightEngine.generate_monthly_insights(year, month, currency)
    if insights:
        insight_text = Text()
        for emoji, text, style in insights:
            insight_text.append(f"  {emoji} ", style="bold")
            insight_text.append(f"{text}\n", style=style)
        console.print(Panel(
            insight_text,
            title="[bold]💡 Insights Bulan Ini[/]",
            border_style="bright_yellow",
        ))


def menu_transactions():
    """Menu manajemen transaksi."""
    while True:
        console.clear()
        print_header("💳 Manajemen Transaksi")
        choice = show_menu("Transaksi", [
            "➕ Tambah Pemasukan",
            "➖ Tambah Pengeluaran",
            "📋 Lihat Semua Transaksi",
            "🔍 Cari Transaksi",
            "✏️  Edit Transaksi",
            "🗑️  Hapus Transaksi",
        ])
        if choice == -1:
            break
        elif choice == 0:
            add_transaction("income")
        elif choice == 1:
            add_transaction("expense")
        elif choice == 2:
            view_transactions()
        elif choice == 3:
            search_transactions()
        elif choice == 4:
            edit_transaction()
        elif choice == 5:
            delete_transaction()


def add_transaction(trans_type: str):
    """Tambah transaksi baru."""
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    label = TRANSACTION_TYPE_LABELS[trans_type]
    print_header(f"➕ Tambah {label}")

    categories = CategoryModel.get_all(trans_type)
    if not categories:
        print_error("Tidak ada kategori. Buat kategori terlebih dahulu.")
        return
    console.print(f"  [bold]Pilih Kategori {label}:[/]")
    cat_idx = prompt_choice_from_list(
        "Kategori",
        categories,
        lambda c: f"{c['icon']} {c['name']}"
    )
    if cat_idx is None:
        return
    category = categories[cat_idx]

    accounts = AccountModel.get_all()
    if not accounts:
        print_error("Tidak ada akun. Buat akun terlebih dahulu.")
        return
    console.print(f"\n  [bold]Pilih Akun:[/]")
    acc_idx = prompt_choice_from_list(
        "Akun",
        accounts,
        lambda a: f"{a['icon']} {a['name']} ({format_currency(a['balance'], currency)})"
    )
    if acc_idx is None:
        return
    account = accounts[acc_idx]

    amount = prompt_amount(f"Jumlah {label}")
    if amount is None:
        return

    description = prompt_text("Deskripsi", required=False)

    date_str = prompt_date("Tanggal")
    if date_str is None:
        return

    note = prompt_text("Catatan (opsional)", required=False)

    tags = prompt_text("Tags (pisah koma, opsional)", required=False)

    console.print()
    console.print(Panel(
        f"  Tipe     : [bold]{label}[/]\n"
        f"  Kategori : {category['icon']} {category['name']}\n"
        f"  Akun     : {account['icon']} {account['name']}\n"
        f"  Jumlah   : [bold]{format_currency(amount, currency)}[/]\n"
        f"  Tanggal  : {format_date(date_str)}\n"
        f"  Deskripsi: {description or '—'}\n"
        f"  Note     : {note or '—'}\n"
        f"  Tags     : {tags or '—'}",
        title="[bold]📝 Konfirmasi Transaksi[/]",
        border_style="bright_cyan",
    ))

    if prompt_confirm("Simpan transaksi ini?", default=True):
        TransactionModel.create(
            trans_type, amount, category["id"], account["id"],
            description, date_str, note, tags
        )
        print_success(f"{label} {format_currency(amount, currency)} berhasil disimpan!")
    else:
        print_warning("Transaksi dibatalkan.")
    input("\n  Tekan Enter untuk lanjut...")


def view_transactions():
    """Lihat semua transaksi."""
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    transactions = TransactionModel.get_all(limit=50)
    console.clear()
    print_header("📋 Semua Transaksi")
    render_transaction_table(transactions, currency)
    input("\n  Tekan Enter untuk kembali...")


def search_transactions():
    """Cari transaksi."""
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    print_header("🔍 Cari Transaksi")
    keyword = prompt_text("Kata kunci")
    results = TransactionModel.get_all(limit=50, search=keyword)
    console.clear()
    print_header(f"🔍 Hasil Pencarian: '{keyword}'")
    render_transaction_table(results, currency, f"Hasil: {len(results)} transaksi")
    input("\n  Tekan Enter untuk kembali...")


def edit_transaction():
    """Edit transaksi berdasarkan ID."""
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    print_header("✏️ Edit Transaksi")
    raw = prompt_text("ID Transaksi")
    try:
        tx_id = int(raw)
    except ValueError:
        print_error("ID tidak valid.")
        return
    tx = TransactionModel.get_by_id(tx_id)
    if not tx:
        print_error("Transaksi tidak ditemukan.")
        input("\n  Tekan Enter untuk kembali...")
        return

    console.print(f"\n  Transaksi saat ini:")
    console.print(f"  Jumlah   : {format_currency(tx['amount'], currency)}")
    console.print(f"  Deskripsi: {tx.get('description', '—')}")
    console.print(f"  Tanggal  : {format_date(tx['date'])}\n")

    amount = prompt_amount("Jumlah baru")
    if amount is None:
        amount = tx["amount"]
    desc = prompt_text("Deskripsi baru", default=tx.get("description", ""), required=False)
    date_str = prompt_date("Tanggal baru")
    if date_str is None:
        date_str = tx["date"]
    note = prompt_text("Note baru", default=tx.get("note", ""), required=False)
    tags = prompt_text("Tags baru", default=tx.get("tags", ""), required=False)

    if prompt_confirm("Simpan perubahan?", default=True):
        TransactionModel.update(tx_id, amount, tx["category_id"],
                                tx["account_id"], desc, date_str, note, tags)
        print_success("Transaksi berhasil diupdate!")
    input("\n  Tekan Enter untuk kembali...")


def delete_transaction():
    """Hapus transaksi berdasarkan ID."""
    print_header("🗑️ Hapus Transaksi")
    raw = prompt_text("ID Transaksi yang akan dihapus")
    try:
        tx_id = int(raw)
    except ValueError:
        print_error("ID tidak valid.")
        return
    tx = TransactionModel.get_by_id(tx_id)
    if not tx:
        print_error("Transaksi tidak ditemukan.")
        input("\n  Tekan Enter untuk kembali...")
        return

    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    console.print(f"\n  [bold red]HAPUS:[/] {tx.get('description', '—')} "
                  f"— {format_currency(tx['amount'], currency)}")
    if prompt_confirm("Yakin hapus?", default=False):
        TransactionModel.delete(tx_id)
        print_success("Transaksi berhasil dihapus.")
    input("\n  Tekan Enter untuk kembali...")


def menu_categories():
    while True:
        console.clear()
        print_header("📂 Manajemen Kategori")
        choice = show_menu("Kategori", [
            "📋 Lihat Semua Kategori",
            "➕ Tambah Kategori",
            "🗑️  Hapus Kategori Kustom",
        ])
        if choice == -1:
            break
        elif choice == 0:
            categories = CategoryModel.get_all()
            console.clear()
            print_header("📂 Semua Kategori")
            render_category_table(categories)
            input("\n  Tekan Enter untuk kembali...")
        elif choice == 1:
            add_category()
        elif choice == 2:
            delete_category()


def add_category():
    print_header("➕ Tambah Kategori")
    name = prompt_text("Nama kategori")
    console.print("  Tipe: [1] Pemasukan  [2] Pengeluaran")
    t = prompt_text("Pilih tipe", default="2")
    cat_type = "income" if t == "1" else "expense"
    icon = prompt_text("Icon (emoji)", default="📦")
    color = prompt_text("Warna (hex)", default="#AED6F1")
    CategoryModel.create(name, cat_type, icon, color)
    print_success(f"Kategori '{name}' berhasil ditambahkan!")
    input("\n  Tekan Enter untuk kembali...")


def delete_category():
    cats = [c for c in CategoryModel.get_all() if not c["is_default"]]
    if not cats:
        print_info("Tidak ada kategori kustom untuk dihapus.")
        input("\n  Tekan Enter untuk kembali...")
        return
    idx = prompt_choice_from_list("Pilih kategori", cats,
                                   lambda c: f"{c['icon']} {c['name']} ({c['type']})")
    if idx is not None and prompt_confirm("Yakin hapus?"):
        CategoryModel.delete(cats[idx]["id"])
        print_success("Kategori dihapus.")
    input("\n  Tekan Enter untuk kembali...")


def menu_budgets():
    while True:
        console.clear()
        print_header("💰 Manajemen Budget")
        choice = show_menu("Budget", [
            "📊 Lihat Budget Bulan Ini",
            "➕ Set Budget Kategori",
            "📋 Salin Budget ke Bulan Depan",
            "🗑️  Hapus Budget",
        ])
        if choice == -1:
            break
        elif choice == 0:
            view_budgets()
        elif choice == 1:
            set_budget()
        elif choice == 2:
            copy_budget()
        elif choice == 3:
            delete_budget()


def view_budgets():
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    today = date.today()
    budgets = BudgetModel.get_all_for_month(today.year, today.month)
    console.clear()
    print_header("💰 Budget Bulan Ini", f"{month_name(today.month)} {today.year}")
    render_budget_table(budgets, currency)
    input("\n  Tekan Enter untuk kembali...")


def set_budget():
    print_header("➕ Set Budget")
    cats = CategoryModel.get_all("expense")
    idx = prompt_choice_from_list("Pilih kategori expense", cats,
                                   lambda c: f"{c['icon']} {c['name']}")
    if idx is None:
        return
    amount = prompt_amount("Jumlah budget bulanan")
    if amount is None:
        return
    today = date.today()
    BudgetModel.create_or_update(cats[idx]["id"], amount, today.year, today.month)
    print_success("Budget berhasil diset!")
    input("\n  Tekan Enter untuk kembali...")


def copy_budget():
    today = date.today()
    count = BudgetModel.copy_to_next_month(today.year, today.month)
    print_success(f"{count} budget disalin ke bulan depan.")
    input("\n  Tekan Enter untuk kembali...")


def delete_budget():
    today = date.today()
    budgets = BudgetModel.get_all_for_month(today.year, today.month)
    if not budgets:
        print_info("Tidak ada budget.")
        input("\n  Tekan Enter untuk kembali...")
        return
    idx = prompt_choice_from_list("Pilih budget", budgets,
                                   lambda b: f"{b.get('category_icon','')} {b['category_name']} — {format_currency(b['amount'])}")
    if idx is not None and prompt_confirm("Yakin hapus?"):
        BudgetModel.delete(budgets[idx]["id"])
        print_success("Budget dihapus.")
    input("\n  Tekan Enter untuk kembali...")


def menu_goals():
    while True:
        console.clear()
        print_header("🎯 Savings Goals")
        choice = show_menu("Goals", [
            "📋 Lihat Goals",
            "➕ Tambah Goal Baru",
            "💵 Tambah Kontribusi",
            "🗑️  Hapus Goal",
        ])
        if choice == -1:
            break
        elif choice == 0:
            view_goals()
        elif choice == 1:
            add_goal()
        elif choice == 2:
            add_contribution()
        elif choice == 3:
            delete_goal()


def view_goals():
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    goals = GoalModel.get_all("all")
    console.clear()
    print_header("🎯 Savings Goals")
    render_goals_table(goals, currency)
    input("\n  Tekan Enter untuk kembali...")


def add_goal():
    print_header("➕ Tambah Goal")
    name = prompt_text("Nama goal")
    target = prompt_amount("Target jumlah")
    if target is None:
        return
    deadline = prompt_text("Deadline (YYYY-MM-DD, kosong = tanpa deadline)", required=False)
    icon = prompt_text("Icon (emoji)", default="🎯")
    color = prompt_text("Warna (hex)", default="#2ECC71")
    desc = prompt_text("Deskripsi (opsional)", required=False)
    GoalModel.create(name, target, deadline or None, icon, color, desc)
    print_success(f"Goal '{name}' berhasil dibuat!")
    input("\n  Tekan Enter untuk kembali...")


def add_contribution():
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    goals = GoalModel.get_all("active")
    if not goals:
        print_info("Tidak ada goal aktif.")
        input("\n  Tekan Enter untuk kembali...")
        return
    idx = prompt_choice_from_list("Pilih goal", goals,
                                   lambda g: f"{g['icon']} {g['name']} — {format_currency(g['current_amount'], currency)}/{format_currency(g['target_amount'], currency)}")
    if idx is None:
        return
    amount = prompt_amount("Jumlah kontribusi")
    if amount is None:
        return
    note = prompt_text("Catatan (opsional)", required=False)
    GoalModel.add_contribution(goals[idx]["id"], amount, note)
    print_success(f"Kontribusi {format_currency(amount, currency)} ditambahkan!")
    input("\n  Tekan Enter untuk kembali...")


def delete_goal():
    goals = GoalModel.get_all("all")
    if not goals:
        print_info("Tidak ada goal.")
        input("\n  Tekan Enter untuk kembali...")
        return
    idx = prompt_choice_from_list("Pilih goal", goals,
                                   lambda g: f"{g['icon']} {g['name']}")
    if idx is not None and prompt_confirm("Yakin hapus?"):
        GoalModel.delete(goals[idx]["id"])
        print_success("Goal dihapus.")
    input("\n  Tekan Enter untuk kembali...")


def menu_analytics():
    while True:
        console.clear()
        print_header("📊 Analytics & Reports")
        choice = show_menu("Analytics", [
            "📊 Chart Pengeluaran per Kategori",
            "📈 Tren Bulanan (Tahunan)",
            "💰 Budget vs Realisasi",
            "⚖️  Income vs Expense",
            "🌟 Net Worth",
            "📤 Export Data ke CSV",
        ])
        if choice == -1:
            break
        elif choice == 0:
            gen_chart_category()
        elif choice == 1:
            gen_chart_trend()
        elif choice == 2:
            gen_chart_budget()
        elif choice == 3:
            gen_chart_ive()
        elif choice == 4:
            show_net_worth()
        elif choice == 5:
            export_csv()


def gen_chart_category():
    today = date.today()
    with with_spinner("Membuat chart"):
        path = chart_expense_by_category(today.year, today.month)
    if path:
        print_success(f"Chart disimpan: {path}")
        os.startfile(path) if os.name == "nt" else os.system(f"open '{path}'")
    else:
        print_info("Tidak ada data pengeluaran bulan ini.")
    input("\n  Tekan Enter untuk kembali...")


def gen_chart_trend():
    today = date.today()
    with with_spinner("Membuat chart"):
        path = chart_monthly_trend(today.year)
    if path:
        print_success(f"Chart disimpan: {path}")
        os.startfile(path) if os.name == "nt" else os.system(f"open '{path}'")
    else:
        print_info("Tidak ada data tahun ini.")
    input("\n  Tekan Enter untuk kembali...")


def gen_chart_budget():
    today = date.today()
    with with_spinner("Membuat chart"):
        path = chart_budget_vs_actual(today.year, today.month)
    if path:
        print_success(f"Chart disimpan: {path}")
        os.startfile(path) if os.name == "nt" else os.system(f"open '{path}'")
    else:
        print_info("Tidak ada budget bulan ini.")
    input("\n  Tekan Enter untuk kembali...")


def gen_chart_ive():
    today = date.today()
    with with_spinner("Membuat chart"):
        path = chart_income_vs_expense(today.year, today.month)
    if path:
        print_success(f"Chart disimpan: {path}")
        os.startfile(path) if os.name == "nt" else os.system(f"open '{path}'")
    else:
        print_info("Tidak ada data bulan ini.")
    input("\n  Tekan Enter untuk kembali...")


def show_net_worth():
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    nw = ReportModel.get_net_worth()
    console.clear()
    print_header("🌟 Net Worth")
    render_net_worth_card(nw, currency)
    input("\n  Tekan Enter untuk kembali...")


def export_csv():
    print_header("📤 Export ke CSV")
    date_from = prompt_date("Dari tanggal")
    if not date_from:
        return
    date_to = prompt_date("Sampai tanggal")
    if not date_to:
        return
    filename = generate_export_filename("transactions")
    filepath = str(EXPORT_DIR / filename)
    count = ReportModel.export_to_csv(date_from, date_to, filepath)
    if count:
        print_success(f"{count} transaksi diekspor ke: {filepath}")
    else:
        print_info("Tidak ada transaksi dalam rentang tersebut.")
    input("\n  Tekan Enter untuk kembali...")


def menu_settings():
    while True:
        console.clear()
        print_header("⚙️ Pengaturan")
        username = db.get_setting("username", "User")
        currency = db.get_setting("currency", DEFAULT_CURRENCY)
        console.print(f"  👤 Username : [bold]{username}[/]")
        console.print(f"  💱 Mata Uang: [bold]{currency}[/]")
        console.print()

        choice = show_menu("Settings", [
            "👤 Ubah Username",
            "💱 Ubah Mata Uang",
            "🏦 Kelola Akun/Rekening",
        ])
        if choice == -1:
            break
        elif choice == 0:
            new_name = prompt_text("Username baru")
            db.set_setting("username", new_name)
            print_success(f"Username diubah ke '{new_name}'.")
            input("\n  Tekan Enter...")
        elif choice == 1:
            from config import CURRENCY_SYMBOLS
            curr_list = list(CURRENCY_SYMBOLS.keys())
            idx = prompt_choice_from_list("Pilih mata uang", curr_list,
                                           lambda c: f"{CURRENCY_SYMBOLS[c]} ({c})")
            if idx is not None:
                db.set_setting("currency", curr_list[idx])
                print_success(f"Mata uang diubah ke {curr_list[idx]}.")
            input("\n  Tekan Enter...")
        elif choice == 2:
            manage_accounts()


def manage_accounts():
    currency = db.get_setting("currency", DEFAULT_CURRENCY)
    while True:
        console.clear()
        print_header("🏦 Kelola Akun")
        accounts = AccountModel.get_all(active_only=False)
        render_account_cards(accounts, currency)
        console.print()
        choice = show_menu("Akun", [
            "➕ Tambah Akun Baru",
            "💰 Set Saldo Manual",
        ])
        if choice == -1:
            break
        elif choice == 0:
            name = prompt_text("Nama akun")
            acc_type = prompt_text("Tipe (bank/cash/ewallet)", default="bank")
            balance = prompt_amount("Saldo awal")
            if balance is None:
                balance = 0
            icon = prompt_text("Icon", default="🏦")
            AccountModel.create(name, acc_type, balance, currency, icon=icon)
            print_success(f"Akun '{name}' berhasil dibuat!")
            input("\n  Tekan Enter...")
        elif choice == 1:
            accs = AccountModel.get_all()
            idx = prompt_choice_from_list("Pilih akun", accs,
                                           lambda a: f"{a['icon']} {a['name']}")
            if idx is not None:
                new_bal = prompt_amount("Saldo baru")
                if new_bal is not None:
                    AccountModel.set_balance(accs[idx]["id"], new_bal)
                    print_success("Saldo diperbarui!")
            input("\n  Tekan Enter...")


def main():
    """Entry point utama aplikasi."""
    try:
        while True:
            show_dashboard()
            choice = show_menu("Menu Utama", [
                "💳 Transaksi",
                "📂 Kategori",
                "💰 Budget",
                "🎯 Savings Goals",
                "📊 Analytics & Reports",
                "⚙️  Pengaturan",
            ], back_label="🚪 Keluar")

            if choice == -1:
                console.print("\n")
                console.print(Align.center(
                    "[bold bright_cyan]👋 Terima kasih telah menggunakan SmartFinance Pro![/]"
                ))
                console.print(Align.center("[dim]Data tersimpan otomatis.[/]\n"))
                break
            elif choice == 0:
                menu_transactions()
            elif choice == 1:
                menu_categories()
            elif choice == 2:
                menu_budgets()
            elif choice == 3:
                menu_goals()
            elif choice == 4:
                menu_analytics()
            elif choice == 5:
                menu_settings()

    except KeyboardInterrupt:
        console.print("\n\n  [bold bright_cyan]👋 Sampai jumpa![/]\n")
        sys.exit(0)


if __name__ == "__main__":
    main()
