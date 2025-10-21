# Quick Start Guide

## Prerequisites

**Python 3.12 (Recommended)**

Pastikan Anda menggunakan Python 3.12 untuk kompatibilitas terbaik.

```bash
python --version
# Should show: Python 3.12.x
```

## Instalasi Dependencies

### macOS/Linux:
```bash
pip3 install -r requirements.txt
```

### Windows:
```bash
pip install -r requirements.txt
```

**Recommended: Use Virtual Environment**
```bash
# Create virtual environment
python -m venv venv

# Activate
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

## Menjalankan Aplikasi

### macOS/Linux:
```bash
python3 main.py
```

### Windows:
```bash
python main.py
```

## Menu Aplikasi

### 1. Create Order
Generate rekomendasi order untuk bulan berikutnya berdasarkan:
- Prediksi kebutuhan bladder (menggunakan XGBoost)
- Stock saat ini
- Onboarding orders (orders dalam perjalanan)
- Safety stock (20% buffer)
- Container constraints (DA, XS, HN rules)

**Output:**
- Detailed order recommendations per spec
- Container allocation (20ft, 40ft)
- Summary by maker
- Export to CSV option

### 2. Model Performance
Melihat performa model machine learning:
- Overall metrics (RMSE, MAE, R², MAPE)
- Top 10 best models
- Models needing improvement
- Performance distribution

### 3. Retrain Model
Retrain semua models dengan data terbaru:
- Automatically trains models untuk semua specs dengan data cukup (≥10 samples)
- Saves models to `models/trained_models/`
- Generates performance metrics

**Note:** Proses training bisa memakan waktu beberapa menit tergantung jumlah specs.

### 4. Exit
Keluar dari aplikasi

## Workflow Pertama Kali

1. **Install dependencies** (sekali saja)
   ```bash
   pip3 install -r requirements.txt
   ```

2. **Run aplikasi**
   ```bash
   python3 main.py
   ```

3. **Train models** (pilih option 3)
   - Ini akan train models untuk semua specs
   - Tunggu hingga selesai (beberapa menit)

4. **Generate order recommendations** (pilih option 1)
   - Sistem akan predict kebutuhan untuk bulan berikutnya
   - Generate order recommendations dengan constraints
   - Export ke CSV jika diperlukan

5. **Check model performance** (pilih option 2)
   - Lihat akurasi predictions
   - Identifikasi specs dengan model yang perlu improvement

## Tips

- **Retrain models** secara berkala ketika ada data baru
- **Safety stock** default 20%, bisa disesuaikan di `order_recommender.py`
- **Lead time** default 6 minggu, bisa disesuaikan di `order_recommender.py`
- **Export CSV** untuk dokumentasi dan sharing dengan tim

## Troubleshooting

### ModuleNotFoundError
Jika muncul error "No module named 'pandas'" atau module lain:
```bash
pip3 install pandas numpy xgboost scikit-learn
```

### Data file not found
Pastikan file `Bladder Machine Learning - Complete.csv` ada di folder yang sama dengan `main.py`

### No models found
Jika belum pernah train models, pilih option 3 (Retrain Model) terlebih dahulu

### Insufficient data for spec
Beberapa specs mungkin tidak punya cukup data (< 10 samples) untuk training. Ini normal dan akan di-skip otomatis.

## File Output

- `order_recommendations_YYYYMMDD_HHMMSS.csv` - Order recommendations dengan timestamp
- `models/trained_models/model_*.pkl` - Trained XGBoost models per spec
- `models/trained_models/model_metrics.csv` - Performance metrics untuk semua models

## Struktur Data Output

Order recommendations CSV berisi:
- `spec` - Bladder spec code
- `maker` - Main maker (DA/XS/HN)
- `predicted_need_ea` - Predicted kebutuhan (EA)
- `current_stock` - Stock saat ini
- `available_stock` - Stock + onboarding
- `net_requirement` - Net kebutuhan setelah consider stock
- `capacity_per_box` - EA per box
- `boxes_needed` - Jumlah box dibutuhkan
- `container_20ft` - Jumlah container 20ft
- `container_40ft` - Jumlah container 40ft
- `total_boxes_ordered` - Total boxes (setelah constraint optimization)
- `total_ea_ordered` - Total EA yang akan di-order
- `excess_ea` - Kelebihan EA (karena full box requirement)
