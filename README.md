
**Personal Finance Tracker & Analytics** — Aplikasi CLI keuangan pribadi yang powerful dengan tampilan terminal yang indah.

##  Fitur

- 📊 **Dashboard** — Ringkasan keuangan real-time dengan insights otomatis
- 💳 **Transaksi** — CRUD pemasukan & pengeluaran dengan multi-akun
- 📂 **Kategori** — Kategori kustom dengan emoji & warna
- 💰 **Budget** — Set & monitor budget per kategori dengan status visual
- 🎯 **Savings Goals** — Target tabungan dengan progress tracker
- 📈 **Analytics** — Chart matplotlib: pie, bar, trend, donut
- 📤 **Export CSV** — Export data ke file CSV
- 🔍 **Search** — Cari transaksi dengan keyword
- 💡 **Smart Insights** — Analisis keuangan otomatis

## 🚀 Cara Menjalankan

```bash
cd projectpy
pip install -r requirements.txt
python main.py
```

## 📁 Struktur

| File | Keterangan |
|---|---|
| `main.py` | Entry point & menu utama |
| `config.py` | Konfigurasi & konstanta |
| `database.py` | SQLite database manager |
| `models.py` | Business logic layer |
| `ui.py` | Rich UI components |
| `analytics.py` | Chart & insight engine |
| `utils.py` | Utility functions |

## 🛠️ Tech Stack

Python 3.10+ • Rich • Matplotlib • Pandas • SQLite3 • Questionary
