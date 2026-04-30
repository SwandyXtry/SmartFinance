

import re
import csv
import os
from datetime import datetime, date
from typing import Optional, Tuple

from config import (
    CURRENCY_SYMBOLS, DEFAULT_CURRENCY,
    DATE_FORMAT, DISPLAY_DATE_FMT,
)



def format_currency(amount: float, currency: str = DEFAULT_CURRENCY,
                    show_sign: bool = False) -> str:
    """
    Format angka menjadi string mata uang yang rapi.
    Contoh: 1500000 → 'Rp 1.500.000'
    """
    symbol = CURRENCY_SYMBOLS.get(currency, currency)
    if currency in ("JPY",):
        formatted = f"{int(amount):,}"
    else:
        formatted = f"{amount:,.0f}"
    sign = "+" if show_sign and amount >= 0 else ""
    return f"{sign}{symbol} {formatted}"


def format_number(num: float, decimal: int = 0) -> str:
    """Format angka dengan separator ribuan."""
    return f"{num:,.{decimal}f}"


def format_percentage(value: float, decimal: int = 1) -> str:
    return f"{value:.{decimal}f}%"


def format_date(date_str: str, fmt_from: str = DATE_FORMAT,
                fmt_to: str = DISPLAY_DATE_FMT) -> str:
    """Ubah format tanggal dari satu format ke format lain."""
    try:
        return datetime.strptime(date_str, fmt_from).strftime(fmt_to)
    except (ValueError, TypeError):
        return date_str or "—"


def format_date_obj(d: date) -> str:
    return d.strftime(DISPLAY_DATE_FMT)


def shorten_text(text: str, max_len: int = 30) -> str:
    """Potong teks panjang dengan elipsis."""
    if not text:
        return "—"
    return text if len(text) <= max_len else text[:max_len - 1] + "…"


def pluralize(count: int, singular: str, plural: str) -> str:
    return singular if count == 1 else plural


def bytes_to_human(size_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"



def validate_amount(raw: str) -> Tuple[bool, float, str]:
    """
    Validasi dan parse jumlah uang.
    Mendukung: '1500000', '1.5jt', '2.5k', '1,500,000'
    Returns: (valid, amount, error_message)
    """
    if not raw or not raw.strip():
        return False, 0.0, "Jumlah tidak boleh kosong."

    cleaned = raw.strip().replace(",", "").replace(".", "")

    match_jt = re.match(r'^([\d.]+)\s*jt?$', raw.strip(), re.IGNORECASE)
    match_rb = re.match(r'^([\d.]+)\s*rb?$', raw.strip(), re.IGNORECASE)
    match_k  = re.match(r'^([\d.]+)\s*k$',  raw.strip(), re.IGNORECASE)

    if match_jt:
        try:
            amount = float(match_jt.group(1)) * 1_000_000
            return True, amount, ""
        except ValueError:
            pass
    elif match_rb:
        try:
            amount = float(match_rb.group(1)) * 1_000
            return True, amount, ""
        except ValueError:
            pass
    elif match_k:
        try:
            amount = float(match_k.group(1)) * 1_000
            return True, amount, ""
        except ValueError:
            pass

    try:
        amount = float(cleaned)
        if amount <= 0:
            return False, 0.0, "Jumlah harus lebih dari 0."
        if amount > 1_000_000_000_000:  # 1 triliun
            return False, 0.0, "Jumlah terlalu besar."
        return True, amount, ""
    except ValueError:
        return False, 0.0, f"Format jumlah tidak valid: '{raw}'"


def validate_date(raw: str) -> Tuple[bool, Optional[date], str]:
    """
    Validasi tanggal.
    Mendukung: 'YYYY-MM-DD', 'DD-MM-YYYY', 'today', 'yesterday'
    """
    if not raw or not raw.strip():
        return False, None, "Tanggal tidak boleh kosong."

    raw = raw.strip().lower()

    if raw in ("today", "hari ini", "sekarang"):
        return True, date.today(), ""

    if raw in ("yesterday", "kemarin"):
        from datetime import timedelta
        return True, date.today() - timedelta(days=1), ""

    formats_to_try = [
        "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y",
        "%Y/%m/%d", "%d %m %Y", "%Y%m%d",
    ]

    for fmt in formats_to_try:
        try:
            parsed = datetime.strptime(raw, fmt).date()
            if parsed > date.today():
                return False, None, "Tanggal tidak boleh di masa depan."
            return True, parsed, ""
        except ValueError:
            continue

    return False, None, f"Format tanggal tidak dikenali: '{raw}'"


def validate_name(raw: str, min_len: int = 2, max_len: int = 50) -> Tuple[bool, str, str]:
    if not raw or not raw.strip():
        return False, "", "Nama tidak boleh kosong."
    name = raw.strip()
    if len(name) < min_len:
        return False, "", f"Nama minimal {min_len} karakter."
    if len(name) > max_len:
        return False, "", f"Nama maksimal {max_len} karakter."
    return True, name, ""


def validate_positive_int(raw: str, label: str = "Angka") -> Tuple[bool, int, str]:
    try:
        val = int(raw.strip())
        if val <= 0:
            return False, 0, f"{label} harus bilangan bulat positif."
        return True, val, ""
    except (ValueError, AttributeError):
        return False, 0, f"{label} tidak valid."



def get_month_range(year: int, month: int) -> Tuple[str, str]:
    """Kembalikan (date_from, date_to) untuk bulan tertentu."""
    import calendar
    last_day = calendar.monthrange(year, month)[1]
    return (
        f"{year}-{month:02d}-01",
        f"{year}-{month:02d}-{last_day:02d}",
    )


def get_year_range(year: int) -> Tuple[str, str]:
    return (f"{year}-01-01", f"{year}-12-31")


def get_week_range() -> Tuple[str, str]:
    from datetime import timedelta
    today = date.today()
    start = today - timedelta(days=today.weekday())
    return start.strftime(DATE_FORMAT), today.strftime(DATE_FORMAT)


def get_last_n_days(n: int) -> Tuple[str, str]:
    from datetime import timedelta
    today = date.today()
    start = today - timedelta(days=n - 1)
    return start.strftime(DATE_FORMAT), today.strftime(DATE_FORMAT)


def month_name(month_num: int) -> str:
    months = [
        "Januari", "Februari", "Maret", "April",
        "Mei", "Juni", "Juli", "Agustus",
        "September", "Oktober", "November", "Desember"
    ]
    try:
        return months[month_num - 1]
    except IndexError:
        return str(month_num)


def day_of_week(date_str: str) -> str:
    days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    try:
        d = datetime.strptime(date_str, DATE_FORMAT)
        return days[d.weekday()]
    except ValueError:
        return ""



def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def safe_filename(name: str) -> str:
    """Ubah nama menjadi nama file yang aman."""
    return re.sub(r'[^\w\-_\.]', '_', name)


def generate_export_filename(prefix: str, ext: str = "csv") -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.{ext}"



def make_progress_bar(ratio: float, width: int = 20) -> str:
    """Buat progress bar teks sederhana."""
    ratio     = max(0.0, min(1.0, ratio))
    filled    = int(ratio * width)
    empty     = width - filled
    bar       = "█" * filled + "░" * empty
    return f"[{bar}]"


def colorize_ratio(ratio: float) -> str:
    """Kembalikan warna Rich berdasarkan rasio."""
    if ratio >= 1.0:
        return "bold red"
    elif ratio >= 0.9:
        return "bright_red"
    elif ratio >= 0.75:
        return "bright_yellow"
    elif ratio >= 0.5:
        return "bright_cyan"
    return "bright_green"



def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def get_terminal_size() -> Tuple[int, int]:
    """Kembalikan (columns, rows) terminal."""
    try:
        size = os.get_terminal_size()
        return size.columns, size.lines
    except OSError:
        return 120, 30


def chunk_list(lst: list, size: int) -> list:
    """Bagi list menjadi sub-list berukuran tertentu."""
    return [lst[i:i + size] for i in range(0, len(lst), size)]
