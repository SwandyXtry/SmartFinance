
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DB_PATH  = DATA_DIR / "smartfinance.db"
EXPORT_DIR = BASE_DIR / "exports"
LOG_DIR    = BASE_DIR / "logs"

for directory in [DATA_DIR, EXPORT_DIR, LOG_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

APP_NAME    = "SmartFinance Pro"
APP_VERSION = "1.0.0"
APP_AUTHOR  = "Antigravity"
APP_DESC    = "Personal Finance Tracker & Analytics"

DEFAULT_CURRENCY = "IDR"
CURRENCY_SYMBOLS = {
    "IDR": "Rp",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "SGD": "S$",
    "MYR": "RM",
    "JPY": "¥",
}

DEFAULT_EXPENSE_CATEGORIES = [
    ("Makanan & Minuman",  "🍔", "#FF6B6B"),
    ("Transportasi",       "🚗", "#4ECDC4"),
    ("Belanja",            "🛍️",  "#45B7D1"),
    ("Tagihan & Utilitas", "💡", "#96CEB4"),
    ("Hiburan",            "🎬", "#FFEAA7"),
    ("Kesehatan",          "🏥", "#DDA0DD"),
    ("Pendidikan",         "📚", "#98D8C8"),
    ("Investasi",          "📈", "#F7DC6F"),
    ("Olahraga",           "🏋️",  "#82E0AA"),
    ("Lain-lain",          "📦", "#AED6F1"),
]

DEFAULT_INCOME_CATEGORIES = [
    ("Gaji",               "💼", "#2ECC71"),
    ("Freelance",          "💻", "#3498DB"),
    ("Bisnis",             "🏪", "#9B59B6"),
    ("Investasi",          "📊", "#E67E22"),
    ("Bonus",              "🎁", "#1ABC9C"),
    ("Lain-lain",          "💰", "#F39C12"),
]

THEME = {
    "primary":     "#00D4FF",
    "secondary":   "#7B2FBE",
    "success":     "#2ECC71",
    "warning":     "#F39C12",
    "danger":      "#E74C3C",
    "info":        "#3498DB",
    "text":        "#FFFFFF",
    "text_dim":    "#95A5A6",
    "bg":          "#1A1A2E",
    "bg_card":     "#16213E",
    "bg_panel":    "#0F3460",
    "income":      "bright_green",
    "expense":     "bright_red",
    "balance":     "bright_cyan",
    "neutral":     "bright_white",
}

CHART_STYLE   = "dark_background"
CHART_FIGSIZE = (12, 6)
CHART_DPI     = 100
CHART_COLORS  = [
    "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4",
    "#FFEAA7", "#DDA0DD", "#98D8C8", "#F7DC6F",
    "#82E0AA", "#AED6F1", "#FF8C94", "#9DE0AD",
]

ITEMS_PER_PAGE = 10

DATE_FORMAT      = "%Y-%m-%d"
DATETIME_FORMAT  = "%Y-%m-%d %H:%M:%S"
DISPLAY_DATE_FMT = "%d %b %Y"
DISPLAY_DT_FMT   = "%d %b %Y, %H:%M"

TRANSACTION_TYPES = ["income", "expense"]
TRANSACTION_TYPE_LABELS = {
    "income":  "Pemasukan",
    "expense": "Pengeluaran",
}

BUDGET_STATUS = {
    "safe":    ("✅ Aman",     "bright_green"),
    "warning": ("⚠️  Waspada", "bright_yellow"),
    "danger":  ("🔴 Bahaya",   "bright_red"),
    "over":    ("💀 Melebihi", "red"),
}
BUDGET_WARNING_THRESHOLD = 0.75   # 75% terpakai → warning
BUDGET_DANGER_THRESHOLD  = 0.90   # 90% terpakai → danger

REPORT_PERIODS = {
    "week":    "7 Hari Terakhir",
    "month":   "Bulan Ini",
    "quarter": "3 Bulan Terakhir",
    "year":    "Tahun Ini",
    "custom":  "Rentang Kustom",
}
