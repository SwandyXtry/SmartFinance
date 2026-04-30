

from datetime import datetime, date, timedelta
from typing import Optional
from dateutil.relativedelta import relativedelta

from database import db
from config import (
    DATE_FORMAT, DATETIME_FORMAT,
    BUDGET_WARNING_THRESHOLD, BUDGET_DANGER_THRESHOLD,
    BUDGET_STATUS,
)


class CategoryModel:
    """CRUD lengkap untuk kategori income & expense."""

    @staticmethod
    def get_all(category_type: Optional[str] = None) -> list:
        if category_type:
            return db.fetchall(
                "SELECT * FROM categories WHERE type=? ORDER BY is_default DESC, name",
                (category_type,)
            )
        return db.fetchall("SELECT * FROM categories ORDER BY type, is_default DESC, name")

    @staticmethod
    def get_by_id(category_id: int) -> Optional[dict]:
        return db.fetchone("SELECT * FROM categories WHERE id=?", (category_id,))

    @staticmethod
    def get_by_name(name: str, category_type: str) -> Optional[dict]:
        return db.fetchone(
            "SELECT * FROM categories WHERE name=? AND type=?", (name, category_type)
        )

    @staticmethod
    def create(name: str, category_type: str, icon: str = "📦", color: str = "#AED6F1") -> int:
        return db.execute(
            "INSERT INTO categories(name, type, icon, color) VALUES(?,?,?,?)",
            (name, category_type, icon, color)
        )

    @staticmethod
    def update(category_id: int, name: str, icon: str, color: str) -> None:
        db.execute(
            "UPDATE categories SET name=?, icon=?, color=? WHERE id=? AND is_default=0",
            (name, icon, color, category_id)
        )

    @staticmethod
    def delete(category_id: int) -> bool:
        cat = CategoryModel.get_by_id(category_id)
        if not cat or cat["is_default"]:
            return False
        db.execute("DELETE FROM categories WHERE id=?", (category_id,))
        return True

    @staticmethod
    def get_usage_count(category_id: int) -> int:
        row = db.fetchone(
            "SELECT COUNT(*) as cnt FROM transactions WHERE category_id=?", (category_id,)
        )
        return row["cnt"] if row else 0


class AccountModel:
    """Manajemen rekening/akun keuangan."""

    @staticmethod
    def get_all(active_only: bool = True) -> list:
        if active_only:
            return db.fetchall("SELECT * FROM accounts WHERE is_active=1 ORDER BY name")
        return db.fetchall("SELECT * FROM accounts ORDER BY is_active DESC, name")

    @staticmethod
    def get_by_id(account_id: int) -> Optional[dict]:
        return db.fetchone("SELECT * FROM accounts WHERE id=?", (account_id,))

    @staticmethod
    def create(name: str, acc_type: str, balance: float, currency: str,
               color: str = "#4ECDC4", icon: str = "🏦",
               description: str = "") -> int:
        return db.execute(
            """INSERT INTO accounts(name, type, balance, currency, color, icon, description)
               VALUES(?,?,?,?,?,?,?)""",
            (name, acc_type, balance, currency, color, icon, description)
        )

    @staticmethod
    def update_balance(account_id: int, delta: float) -> None:
        """Tambah/kurangi saldo akun."""
        db.execute(
            "UPDATE accounts SET balance = balance + ?, updated_at=? WHERE id=?",
            (delta, datetime.now().strftime(DATETIME_FORMAT), account_id)
        )

    @staticmethod
    def set_balance(account_id: int, balance: float) -> None:
        db.execute(
            "UPDATE accounts SET balance=?, updated_at=? WHERE id=?",
            (balance, datetime.now().strftime(DATETIME_FORMAT), account_id)
        )

    @staticmethod
    def deactivate(account_id: int) -> None:
        db.execute(
            "UPDATE accounts SET is_active=0, updated_at=? WHERE id=?",
            (datetime.now().strftime(DATETIME_FORMAT), account_id)
        )

    @staticmethod
    def total_balance() -> float:
        row = db.fetchone("SELECT COALESCE(SUM(balance), 0) as total FROM accounts WHERE is_active=1")
        return row["total"] if row else 0.0



class TransactionModel:
    """CRUD dan query lanjutan untuk transaksi keuangan."""

  
    @staticmethod
    def create(
        trans_type: str,
        amount: float,
        category_id: int,
        account_id: int,
        description: str,
        date_str: str,
        note: str = "",
        tags: str = "",
    ) -> int:
        now = datetime.now().strftime(DATETIME_FORMAT)
        tx_id = db.execute(
            """INSERT INTO transactions
               (type, amount, category_id, account_id, description, note, date, tags, created_at, updated_at)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (trans_type, amount, category_id, account_id, description, note, date_str, tags, now, now)
        )
        delta = amount if trans_type == "income" else -amount
        AccountModel.update_balance(account_id, delta)
        return tx_id

    @staticmethod
    def get_by_id(tx_id: int) -> Optional[dict]:
        return db.fetchone("""
            SELECT t.*, c.name as category_name, c.icon as category_icon,
                   a.name as account_name, a.icon as account_icon
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN accounts   a ON t.account_id  = a.id
            WHERE t.id = ?
        """, (tx_id,))

    @staticmethod
    def get_all(
        limit: int = 50,
        offset: int = 0,
        trans_type: Optional[str] = None,
        category_id: Optional[int] = None,
        account_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        search: Optional[str] = None,
    ) -> list:
        """Query fleksibel dengan filter opsional."""
        query = """
            SELECT t.*, c.name as category_name, c.icon as category_icon,
                   a.name as account_name, a.icon as account_icon
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN accounts   a ON t.account_id  = a.id
            WHERE 1=1
        """
        params = []

        if trans_type:
            query += " AND t.type=?"
            params.append(trans_type)
        if category_id:
            query += " AND t.category_id=?"
            params.append(category_id)
        if account_id:
            query += " AND t.account_id=?"
            params.append(account_id)
        if date_from:
            query += " AND t.date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND t.date <= ?"
            params.append(date_to)
        if search:
            query += " AND (t.description LIKE ? OR t.note LIKE ? OR t.tags LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])

        query += " ORDER BY t.date DESC, t.created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        return db.fetchall(query, tuple(params))

    @staticmethod
    def count(
        trans_type: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        search: Optional[str] = None,
    ) -> int:
        query = "SELECT COUNT(*) as cnt FROM transactions WHERE 1=1"
        params = []
        if trans_type:
            query += " AND type=?"
            params.append(trans_type)
        if date_from:
            query += " AND date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND date <= ?"
            params.append(date_to)
        if search:
            query += " AND (description LIKE ? OR note LIKE ? OR tags LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])
        row = db.fetchone(query, tuple(params))
        return row["cnt"] if row else 0

    @staticmethod
    def update(tx_id: int, amount: float, category_id: int, account_id: int,
               description: str, date_str: str, note: str, tags: str) -> None:
        old = TransactionModel.get_by_id(tx_id)
        if not old:
            return

        old_delta = old["amount"] if old["type"] == "income" else -old["amount"]
        AccountModel.update_balance(old["account_id"], -old_delta)

        db.execute(
            """UPDATE transactions SET amount=?, category_id=?, account_id=?,
               description=?, note=?, date=?, tags=?, updated_at=? WHERE id=?""",
            (amount, category_id, account_id, description, note, date_str, tags,
             datetime.now().strftime(DATETIME_FORMAT), tx_id)
        )

        new_delta = amount if old["type"] == "income" else -amount
        AccountModel.update_balance(account_id, new_delta)

    @staticmethod
    def delete(tx_id: int) -> bool:
        tx = TransactionModel.get_by_id(tx_id)
        if not tx:
            return False
        delta = tx["amount"] if tx["type"] == "income" else -tx["amount"]
        AccountModel.update_balance(tx["account_id"], -delta)
        db.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
        return True

    @staticmethod
    def sum_by_type(trans_type: str, date_from: str, date_to: str) -> float:
        row = db.fetchone(
            "SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type=? AND date BETWEEN ? AND ?",
            (trans_type, date_from, date_to)
        )
        return row["total"] if row else 0.0

    @staticmethod
    def sum_by_category(trans_type: str, date_from: str, date_to: str) -> list:
        return db.fetchall("""
            SELECT c.name, c.icon, c.color,
                   COALESCE(SUM(t.amount), 0) as total,
                   COUNT(t.id) as count
            FROM categories c
            LEFT JOIN transactions t
                ON t.category_id = c.id
                AND t.type = ?
                AND t.date BETWEEN ? AND ?
            WHERE c.type = ?
            GROUP BY c.id
            ORDER BY total DESC
        """, (trans_type, date_from, date_to, trans_type))

    @staticmethod
    def monthly_trend(year: int, trans_type: str) -> list:
        """Tren bulanan untuk grafik."""
        return db.fetchall("""
            SELECT strftime('%m', date) as month,
                   COALESCE(SUM(amount), 0) as total
            FROM transactions
            WHERE strftime('%Y', date) = ? AND type = ?
            GROUP BY month
            ORDER BY month
        """, (str(year), trans_type))

    @staticmethod
    def daily_trend(date_from: str, date_to: str) -> list:
        return db.fetchall("""
            SELECT date, type,
                   COALESCE(SUM(amount), 0) as total
            FROM transactions
            WHERE date BETWEEN ? AND ?
            GROUP BY date, type
            ORDER BY date
        """, (date_from, date_to))

    @staticmethod
    def recent(limit: int = 5) -> list:
        return db.fetchall("""
            SELECT t.*, c.name as category_name, c.icon as category_icon,
                   a.name as account_name
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN accounts   a ON t.account_id  = a.id
            ORDER BY t.date DESC, t.created_at DESC
            LIMIT ?
        """, (limit,))


class BudgetModel:
    """Manajemen budget per kategori."""

    @staticmethod
    def get_all_for_month(year: int, month: int) -> list:
        return db.fetchall("""
            SELECT b.*, c.name as category_name, c.icon as category_icon,
                   COALESCE((
                       SELECT SUM(t.amount)
                       FROM transactions t
                       WHERE t.category_id = b.category_id
                         AND t.type = 'expense'
                         AND strftime('%Y', t.date) = ?
                         AND strftime('%m', t.date) = ?
                   ), 0) as spent
            FROM budgets b
            JOIN categories c ON b.category_id = c.id
            WHERE b.year = ? AND b.month = ? AND b.period = 'monthly'
            ORDER BY c.name
        """, (str(year), f"{month:02d}", year, month))

    @staticmethod
    def get_by_id(budget_id: int) -> Optional[dict]:
        return db.fetchone("SELECT * FROM budgets WHERE id=?", (budget_id,))

    @staticmethod
    def get_by_category_month(category_id: int, year: int, month: int) -> Optional[dict]:
        return db.fetchone(
            "SELECT * FROM budgets WHERE category_id=? AND year=? AND month=? AND period='monthly'",
            (category_id, year, month)
        )

    @staticmethod
    def create_or_update(category_id: int, amount: float, year: int, month: int) -> int:
        existing = BudgetModel.get_by_category_month(category_id, year, month)
        if existing:
            db.execute(
                "UPDATE budgets SET amount=?, updated_at=? WHERE id=?",
                (amount, datetime.now().strftime(DATETIME_FORMAT), existing["id"])
            )
            return existing["id"]
        return db.execute(
            "INSERT INTO budgets(category_id, amount, period, month, year) VALUES(?,?,'monthly',?,?)",
            (category_id, amount, month, year)
        )

    @staticmethod
    def delete(budget_id: int) -> None:
        db.execute("DELETE FROM budgets WHERE id=?", (budget_id,))

    @staticmethod
    def get_status(spent: float, budget: float) -> tuple:
        if budget == 0:
            return BUDGET_STATUS["safe"]
        ratio = spent / budget
        if ratio >= 1.0:
            return BUDGET_STATUS["over"]
        elif ratio >= BUDGET_DANGER_THRESHOLD:
            return BUDGET_STATUS["danger"]
        elif ratio >= BUDGET_WARNING_THRESHOLD:
            return BUDGET_STATUS["warning"]
        return BUDGET_STATUS["safe"]

    @staticmethod
    def copy_to_next_month(from_year: int, from_month: int) -> int:
        """Salin budget bulan ini ke bulan berikutnya."""
        next_date = date(from_year, from_month, 1) + relativedelta(months=1)
        budgets = BudgetModel.get_all_for_month(from_year, from_month)
        count = 0
        for b in budgets:
            existing = BudgetModel.get_by_category_month(
                b["category_id"], next_date.year, next_date.month
            )
            if not existing:
                db.execute(
                    "INSERT INTO budgets(category_id, amount, period, month, year) VALUES(?,?,'monthly',?,?)",
                    (b["category_id"], b["amount"], next_date.month, next_date.year)
                )
                count += 1
        return count


class GoalModel:
    """Manajemen savings goals dan kontribusi."""

    @staticmethod
    def get_all(status: str = "active") -> list:
        if status == "all":
            return db.fetchall("SELECT * FROM goals ORDER BY status, created_at DESC")
        return db.fetchall("SELECT * FROM goals WHERE status=? ORDER BY created_at DESC", (status,))

    @staticmethod
    def get_by_id(goal_id: int) -> Optional[dict]:
        return db.fetchone("SELECT * FROM goals WHERE id=?", (goal_id,))

    @staticmethod
    def create(name: str, target: float, deadline: Optional[str],
               icon: str, color: str, description: str) -> int:
        return db.execute(
            """INSERT INTO goals(name, target_amount, deadline, icon, color, description)
               VALUES(?,?,?,?,?,?)""",
            (name, target, deadline, icon, color, description)
        )

    @staticmethod
    def add_contribution(goal_id: int, amount: float, note: str = "") -> None:
        db.execute(
            "INSERT INTO goal_contributions(goal_id, amount, note) VALUES(?,?,?)",
            (goal_id, amount, note)
        )
        db.execute(
            """UPDATE goals
               SET current_amount = current_amount + ?,
                   status = CASE WHEN current_amount + ? >= target_amount THEN 'achieved' ELSE status END,
                   updated_at = ?
               WHERE id = ?""",
            (amount, amount, datetime.now().strftime(DATETIME_FORMAT), goal_id)
        )

    @staticmethod
    def get_contributions(goal_id: int) -> list:
        return db.fetchall(
            "SELECT * FROM goal_contributions WHERE goal_id=? ORDER BY date DESC",
            (goal_id,)
        )

    @staticmethod
    def update_status(goal_id: int, status: str) -> None:
        db.execute(
            "UPDATE goals SET status=?, updated_at=? WHERE id=?",
            (status, datetime.now().strftime(DATETIME_FORMAT), goal_id)
        )

    @staticmethod
    def delete(goal_id: int) -> None:
        db.execute("DELETE FROM goals WHERE id=?", (goal_id,))

    @staticmethod
    def progress_percent(goal: dict) -> float:
        if goal["target_amount"] == 0:
            return 0.0
        return min(100.0, (goal["current_amount"] / goal["target_amount"]) * 100)

    @staticmethod
    def days_remaining(goal: dict) -> Optional[int]:
        if not goal.get("deadline"):
            return None
        try:
            deadline = datetime.strptime(goal["deadline"], DATE_FORMAT).date()
            return (deadline - date.today()).days
        except ValueError:
            return None


class ReportModel:
    """Laporan dan statistik keuangan."""

    @staticmethod
    def get_monthly_summary(year: int, month: int) -> dict:
        date_from = f"{year}-{month:02d}-01"
        date_to   = f"{year}-{month:02d}-31"
        income  = TransactionModel.sum_by_type("income",  date_from, date_to)
        expense = TransactionModel.sum_by_type("expense", date_from, date_to)
        return {
            "income":      income,
            "expense":     expense,
            "net":         income - expense,
            "savings_rate": (income - expense) / income * 100 if income > 0 else 0,
        }

    @staticmethod
    def get_yearly_summary(year: int) -> dict:
        date_from = f"{year}-01-01"
        date_to   = f"{year}-12-31"
        income  = TransactionModel.sum_by_type("income",  date_from, date_to)
        expense = TransactionModel.sum_by_type("expense", date_from, date_to)
        return {
            "income":      income,
            "expense":     expense,
            "net":         income - expense,
            "savings_rate": (income - expense) / income * 100 if income > 0 else 0,
        }

    @staticmethod
    def get_net_worth() -> dict:
        total_balance = AccountModel.total_balance()
        total_goals   = sum(g["current_amount"] for g in GoalModel.get_all("all"))
        return {
            "liquid_assets": total_balance,
            "savings_goals": total_goals,
            "net_worth":     total_balance + total_goals,
        }

    @staticmethod
    def get_top_expenses(date_from: str, date_to: str, limit: int = 5) -> list:
        return db.fetchall("""
            SELECT t.*, c.name as category_name, c.icon as category_icon,
                   a.name as account_name
            FROM transactions t
            LEFT JOIN categories c ON t.category_id = c.id
            LEFT JOIN accounts   a ON t.account_id  = a.id
            WHERE t.type='expense' AND t.date BETWEEN ? AND ?
            ORDER BY t.amount DESC
            LIMIT ?
        """, (date_from, date_to, limit))

    @staticmethod
    def get_avg_daily_spending(date_from: str, date_to: str) -> float:
        d_from = datetime.strptime(date_from, DATE_FORMAT).date()
        d_to   = datetime.strptime(date_to,   DATE_FORMAT).date()
        days   = max(1, (d_to - d_from).days + 1)
        total  = TransactionModel.sum_by_type("expense", date_from, date_to)
        return total / days

    @staticmethod
    def export_to_csv(date_from: str, date_to: str, filepath: str) -> int:
        """Export transaksi ke file CSV."""
        import csv
        transactions = TransactionModel.get_all(
            limit=99999, date_from=date_from, date_to=date_to
        )
        if not transactions:
            return 0

        fieldnames = [
            "id", "date", "type", "amount", "category_name",
            "account_name", "description", "note", "tags", "created_at"
        ]

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for tx in transactions:
                writer.writerow({k: tx.get(k, "") for k in fieldnames})

        return len(transactions)
