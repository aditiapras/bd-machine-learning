# Bladder Machine Learning

Project untuk memprediksi kebutuhan bladder dan membuat rekomendasi order menggunakan XGBoost.

## 📚 Documentation

- **[GUIDE.md](GUIDE.md)** - Project specification & requirements
- **[QUICKSTART.md](QUICKSTART.md)** - Quick start guide
- **[INSTALLATION.md](INSTALLATION.md)** - Detailed installation instructions
- **[IMPROVEMENTS.md](IMPROVEMENTS.md)** - Model improvements & fine-tuning details
- **[TEST_RESULTS_SUMMARY.md](TEST_RESULTS_SUMMARY.md)** - Comprehensive test results
- **[PARAMETER_TUNING_GUIDE.md](PARAMETER_TUNING_GUIDE.md)** - How to adjust system behavior
- **[TESTING_GUIDE.md](TESTING_GUIDE.md)** - Testing methodology
- **[test/README.md](test/README.md)** - Testing suite documentation

## Setup

### Prerequisites
- **Python 3.12** (recommended) or Python 3.10+
- pip (Python package manager)

**Note:** Python 3.12 is recommended for best compatibility. Python 3.14 may have compatibility issues with some packages.

### Installation

1. **Install dependencies:**
```bash
pip3 install -r requirements.txt
```

Or if you prefer using virtual environment (recommended):
```bash
# Create virtual environment (Python 3.12)
python3.12 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```

**For Windows users with Python 3.12:**
```bash
# Create virtual environment
python -m venv venv

# Activate
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

2. **Verify data file:**
Make sure `Bladder Machine Learning - Complete.csv` is in the project root directory.

3. **Run aplikasi:**
```bash
python3 main.py
```

### First Time Usage

When you run the application for the first time:
1. Select option **3 (Retrain Model)** to train models with your data
2. Wait for training to complete (this may take a few minutes)
3. Then you can use option **1 (Create Order)** to generate recommendations

## Struktur Project

```
machine-learning/
├── data/
│   └── Bladder Machine Learning - Complete.csv
├── models/
│   └── trained_models/
├── src/
│   ├── data_preprocessing.py
│   ├── feature_engineering.py
│   ├── model_training.py
│   ├── constraint_optimizer.py
│   └── order_recommender.py
├── main.py
├── requirements.txt
├── GUIDE.md
└── README.md
```

## Features

- Prediksi kebutuhan bladder per spec menggunakan XGBoost
- Rekomendasi order dengan constraint optimization
- Safety stock calculation (1.5 bulan minimum coverage)
- Evaluasi model (RMSE, R-Squared, MAPE)
- CLI interface untuk manajemen order
- Backtesting & order comparison tools

## Menu CLI

1. **Create Order** - Generate rekomendasi order untuk bulan berikutnya
2. **Model Performance** - Lihat performa model (RMSE, R-Squared)
3. **Retrain Model** - Retrain model dengan data terbaru
4. **Exit** - Keluar dari aplikasi

## Testing & Backtesting

Sistem ini dilengkapi dengan comprehensive testing tools untuk validasi model:

### Backtest September 2025
Test akurasi prediksi dengan membandingkan predictions vs actual data September:
```bash
python3 test/backtest_september.py
```

**Output:**
- Prediction accuracy by spec (RMSE, MAE, MAPE, R²)
- Box prediction accuracy
- Performance by maker
- Detailed comparison report

### Order Comparison
Compare ML order recommendations vs actual orders yang dibuat:
```bash
python3 test/compare_orders_september.py
```

**Output:**
- Agreement rate (berapa % specs yang sama-sama di-order)
- EA and box comparison metrics
- ML only vs Actual only analysis

### Run All Tests
Jalankan semua tests sekaligus:
```bash
python3 test/run_all_tests.py
```

Lihat `test/README.md` untuk dokumentasi lengkap tentang testing.

## Safety Stock Calculation

Sistem menggunakan metode adaptive untuk safety stock:
- **Minimum coverage:** 1.5 bulan
- **Calculation method:** Pilih antara 3-month atau 6-month average (yang lebih akurat)
- **Formula:** Stock / Average Scrap (3 atau 6 bulan terakhir)
- **Requirement:** Jika coverage < 1.5 bulan, order additional stock
