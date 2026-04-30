
import sqlite3
import logging
from datetime import datetime
from contextlib import contextmanager
from pathlib import Path

from config import DB_PATH, LOG_DIR, DATETIME_FORMAT

logging.basicConfig(
    filename=LOG_DIR / "smartfinance.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt=DATETIME_FORMAT,
)
logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Mengelola seluruh operasi database SQLite:
    - Koneksi dengan context manager
    - Migrasi tabel otomatis
    - CRUD generik untuk model
    """

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = str(db_path)
        self._initialize_database()

    @contextmanager
    def get_connection(self):
        """Context manager yang memastikan koneksi selalu ditutup."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row          # Akses kolom by name
        conn.execute("PRAGMA foreign_keys = ON") # Aktifkan FK constraint
        conn.execute("PRAGMA journal_mode = WAL") # Write-Ahead Logging
        try:
            yield conn
            conn.commit()
        except sqlite3.Error as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def _initialize_database(self):
        """Buat semua tabel jika belum ada."""
        with self.get_connection() as conn:
            self._create_tables(conn)
            self._run_migrations(conn)
        logger.info("Database initialized successfully.")

    def _create_tables(self, conn: sqlite3.Connection):
        """Definisi schema seluruh tabel."""
        conn.executescript("""
            -- ─── Tabel Pengaturan Pengguna ─────────────────────────
            CREATE TABLE IF NOT EXISTS settings (
                key         TEXT PRIMARY KEY,
                value       TEXT NOT NULL,
                updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );

            -- ─── Tabel Kategori ─────────────────────────────────────
            CREATE TABLE IF NOT EXISTS categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL,
                type        TEXT    NOT NULL CHECK(type IN ('income', 'expense')),
                icon        TEXT    NOT NULL DEFAULT '📦',
                color       TEXT    NOT NULL DEFAULT '#AED6F1',
                is_default  INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                UNIQUE(name, type)
            );

            -- ─── Tabel Akun/Rekening ────────────────────────────────
            CREATE TABLE IF NOT EXISTS accounts (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT    NOT NULL UNIQUE,
                type        TEXT    NOT NULL DEFAULT 'bank',
                balance     REAL    NOT NULL DEFAULT 0.0,
                currency    TEXT    NOT NULL DEFAULT 'IDR',
                color       TEXT    NOT NULL DEFAULT '#4ECDC4',
                icon        TEXT    NOT NULL DEFAULT '🏦',
                description TEXT,
                is_active   INTEGER NOT NULL DEFAULT 1,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            -- ─── Tabel Transaksi ────────────────────────────────────
            CREATE TABLE IF NOT EXISTS transactions (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                type         TEXT    NOT NULL CHECK(type IN ('income', 'expense', 'transfer')),
                amount       REAL    NOT NULL CHECK(amount > 0),
                category_id  INTEGER REFERENCES categories(id) ON DELETE SET NULL,
                account_id   INTEGER REFERENCES accounts(id)   ON DELETE SET NULL,
                description  TEXT,
                note         TEXT,
                date         TEXT    NOT NULL,
                tags         TEXT,
                is_recurring INTEGER NOT NULL DEFAULT 0,
                recurring_id INTEGER,
                created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            -- ─── Tabel Budget ───────────────────────────────────────
            CREATE TABLE IF NOT EXISTS budgets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
                amount      REAL    NOT NULL CHECK(amount > 0),
                period      TEXT    NOT NULL DEFAULT 'monthly' CHECK(period IN ('weekly','monthly','yearly')),
                month       INTEGER,
                year        INTEGER NOT NULL,
                created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at  TEXT    NOT NULL DEFAULT (datetime('now')),
                UNIQUE(category_id, period, month, year)
            );

            -- ─── Tabel Savings Goals ────────────────────────────────
            CREATE TABLE IF NOT EXISTS goals (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT    NOT NULL,
                target_amount REAL    NOT NULL CHECK(target_amount > 0),
                current_amount REAL   NOT NULL DEFAULT 0.0,
                deadline      TEXT,
                icon          TEXT    NOT NULL DEFAULT '🎯',
                color         TEXT    NOT NULL DEFAULT '#2ECC71',
                description   TEXT,
                status        TEXT    NOT NULL DEFAULT 'active' CHECK(status IN ('active','achieved','cancelled')),
                created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            -- ─── Tabel Goal Contributions ───────────────────────────
            CREATE TABLE IF NOT EXISTS goal_contributions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_id     INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
                amount      REAL    NOT NULL CHECK(amount > 0),
                note        TEXT,
                date        TEXT    NOT NULL DEFAULT (date('now')),
                created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            -- ─── Index untuk Query Cepat ────────────────────────────
            CREATE INDEX IF NOT EXISTS idx_transactions_date
                ON transactions(date);
            CREATE INDEX IF NOT EXISTS idx_transactions_type
                ON transactions(type);
            CREATE INDEX IF NOT EXISTS idx_transactions_category
                ON transactions(category_id);
            CREATE INDEX IF NOT EXISTS idx_budgets_year_month
                ON budgets(year, month);
        """)

    def _run_migrations(self, conn: sqlite3.Connection):
        """Tandai versi schema dan jalankan migrasi jika perlu."""
        row = conn.execute("SELECT value FROM settings WHERE key='schema_version'").fetchone()
        current_version = int(row["value"]) if row else 0

        migrations = {
            1: self._migration_v1_seed_defaults,
        }

        for version, migration_fn in sorted(migrations.items()):
            if current_version < version:
                migration_fn(conn)
                conn.execute(
                    "INSERT OR REPLACE INTO settings(key, value, updated_at) VALUES(?,?,?)",
                    ("schema_version", str(version), datetime.now().strftime(DATETIME_FORMAT))
                )
                logger.info(f"Migration v{version} applied.")

    def _migration_v1_seed_defaults(self, conn: sqlite3.Connection):
        """Seed data default: kategori dan akun awal."""
        from config import DEFAULT_EXPENSE_CATEGORIES, DEFAULT_INCOME_CATEGORIES

        for name, icon, color in DEFAULT_EXPENSE_CATEGORIES:
            conn.execute(
                "INSERT OR IGNORE INTO categories(name, type, icon, color, is_default) VALUES(?,?,?,?,1)",
                (name, "expense", icon, color)
            )

        for name, icon, color in DEFAULT_INCOME_CATEGORIES:
            conn.execute(
                "INSERT OR IGNORE INTO categories(name, type, icon, color, is_default) VALUES(?,?,?,?,1)",
                (name, "income", icon, color)
            )

        default_accounts = [
            ("Dompet Tunai",   "cash",    0.0,  "#F39C12", "👛"),
            ("Rekening Bank",  "bank",    0.0,  "#3498DB", "🏦"),
            ("E-Wallet",       "ewallet", 0.0,  "#9B59B6", "📱"),
        ]
        for name, acc_type, balance, color, icon in default_accounts:
            conn.execute(
                "INSERT OR IGNORE INTO accounts(name, type, balance, color, icon) VALUES(?,?,?,?,?)",
                (name, acc_type, balance, color, icon)
            )

        default_settings = [
            ("currency",   "IDR"),
            ("username",   "User"),
            ("app_theme",  "dark"),
        ]
        for key, value in default_settings:
            conn.execute(
                "INSERT OR IGNORE INTO settings(key, value, updated_at) VALUES(?,?,?)",
                (key, value, datetime.now().strftime(DATETIME_FORMAT))
            )

    def fetchall(self, query: str, params: tuple = ()) -> list:
        with self.get_connection() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def fetchone(self, query: str, params: tuple = ()) -> dict | None:
        with self.get_connection() as conn:
            row = conn.execute(query, params).fetchone()
            return dict(row) if row else None

    def execute(self, query: str, params: tuple = ()) -> int:
        """Jalankan query dan kembalikan lastrowid."""
        with self.get_connection() as conn:
            cursor = conn.execute(query, params)
            return cursor.lastrowid

    def execute_many(self, query: str, params_list: list):
        with self.get_connection() as conn:
            conn.executemany(query, params_list)

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.fetchone("SELECT value FROM settings WHERE key=?", (key,))
        return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        self.execute(
            "INSERT OR REPLACE INTO settings(key, value, updated_at) VALUES(?,?,?)",
            (key, value, datetime.now().strftime(DATETIME_FORMAT))
        )


db = DatabaseManager()
