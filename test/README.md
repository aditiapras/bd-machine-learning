# Test & Backtesting

Folder ini berisi scripts untuk testing dan backtesting model machine learning.

## Scripts Available

### 1. `backtest_september.py`
**Backtest prediksi scrap untuk September 2025**

**Apa yang dilakukan:**
- Train model dengan data sampai **Agustus 2025**
- Predict scrap untuk **September 2025**
- Compare predictions dengan **actual scrap September**
- Calculate accuracy metrics

**Metrics yang dihitung:**
- **By Spec:** RMSE, MAE, MAPE, R² untuk setiap spec
- **By Box:** Box prediction accuracy
- **By Quantity:** EA prediction accuracy

**Cara menjalankan:**
```bash
python3 test/backtest_september.py
```

**Output:**
- Console report dengan metrics
- `backtest_september_results_*.csv` - Detailed results per spec
- `backtest_september_summary_*.txt` - Summary report

---

### 2. `compare_orders_september.py`
**Compare ML order recommendations vs actual orders September**

**Apa yang dilakukan:**
- Train model dengan data sampai Agustus 2025
- Generate order recommendations untuk September
- Extract actual orders yang dibuat di September
- Compare ML recommendations vs actual orders

**Metrics yang dihitung:**
- **Agreement Rate:** Berapa % specs yang sama-sama di-order
- **EA Comparison:** MAE, MAPE, RMSE untuk quantity
- **Box Comparison:** MAE, MAPE, RMSE untuk boxes
- **Perfect Matches:** Berapa specs yang exact match

**Cara menjalankan:**
```bash
python3 test/compare_orders_september.py
```

**Output:**
- Console report dengan comparison
- `order_comparison_september_*.csv` - Detailed comparison
- `order_comparison_report_*.txt` - Comparison report

---

### 3. `run_all_tests.py`
**Run semua tests sekaligus**

**Cara menjalankan:**
```bash
python3 test/run_all_tests.py
```

---

## Interpretasi Results

### Backtest September Results

#### RMSE (Root Mean Square Error)
- **Lower is better**
- Mengukur average prediction error
- Dalam satuan EA (bladder)
- **Good:** < 50 EA
- **Fair:** 50-100 EA
- **Poor:** > 100 EA

#### MAPE (Mean Absolute Percentage Error)
- **Lower is better**
- Percentage error
- **Excellent:** < 10%
- **Good:** 10-20%
- **Fair:** 20-30%
- **Poor:** > 30%

#### R² (R-Squared)
- **Higher is better** (0 to 1)
- Proportion of variance explained
- **Excellent:** > 0.8
- **Good:** 0.6-0.8
- **Fair:** 0.4-0.6
- **Poor:** < 0.4

#### Box Accuracy
- **Perfect predictions:** Box prediction exactly matches actual
- **Box MAE:** Average box difference
- **Good:** > 80% perfect predictions
- **Fair:** 60-80% perfect predictions
- **Poor:** < 60% perfect predictions

---

### Order Comparison Results

#### Agreement Rate
- Percentage of specs yang both ML and actual ordered
- **High agreement (>80%):** ML captures most ordering decisions
- **Medium agreement (60-80%):** ML misses some specs
- **Low agreement (<60%):** ML and actual significantly different

#### EA/Box Comparison
- **MAE:** Average difference in quantity/boxes
- **MAPE:** Percentage difference
- **Perfect Matches:** Exact same quantity ordered

#### Categories
- **Both ordered:** ML recommended AND actual ordered (good alignment)
- **ML only:** ML recommended but NOT ordered (potential over-ordering)
- **Actual only:** Ordered but ML DIDN'T recommend (ML missed it)

---

## Understanding the Results

### Good Model Performance
- MAPE < 20%
- R² > 0.6
- Box accuracy > 70%
- Agreement rate > 70%

### Areas for Improvement
- High MAPE (>30%) → Model needs more features or data
- Low R² (<0.4) → Pattern not captured well
- Low box accuracy → Capacity calculation issues
- Low agreement rate → Safety stock logic needs adjustment

### Common Issues

#### ML recommends but not ordered (ML only)
**Possible reasons:**
- ML is conservative (includes safety stock)
- Actual decision based on other factors (budget, storage)
- ML overestimated demand

#### Ordered but ML didn't recommend (Actual only)
**Possible reasons:**
- ML underestimated demand
- Emergency order (not predictable)
- Strategic stocking decision
- ML missed pattern

---

## Files Generated

### Backtest Files
- `backtest_september_results_YYYYMMDD_HHMMSS.csv`
  - Columns: spec, maker, actual_scrap, predicted_scrap, error, pct_error, boxes, etc.
  
- `backtest_september_summary_YYYYMMDD_HHMMSS.txt`
  - Overall metrics
  - Performance by maker
  - Top 10 best/worst predictions
  - Error distribution

### Comparison Files
- `order_comparison_september_YYYYMMDD_HHMMSS.csv`
  - Columns: spec, maker, ml_order, actual_order, difference, match_status, etc.
  
- `order_comparison_report_YYYYMMDD_HHMMSS.txt`
  - Agreement statistics
  - EA and box comparison
  - Detailed comparison per spec
  - ML only / Actual only lists

### Model Files
- `models_backtest/` - Models trained untuk backtest
- `models_order_comparison/` - Models trained untuk order comparison

---

## Tips

1. **Run backtest first** untuk lihat prediction accuracy
2. **Then run order comparison** untuk lihat order decision accuracy
3. **Compare results** - jika prediction good tapi order comparison poor, kemungkinan safety stock logic perlu adjustment
4. **Check by maker** - beberapa maker mungkin lebih predictable
5. **Look at error distribution** - identify specs yang consistently poor

---

## Next Steps

Berdasarkan results:

### If prediction accuracy is good (MAPE < 20%)
✅ Model is working well
→ Focus on order optimization logic

### If prediction accuracy is poor (MAPE > 30%)
❌ Model needs improvement
→ Add more features, collect more data, or try different model

### If agreement rate is low (<60%)
❌ Order logic doesn't match actual decisions
→ Adjust safety stock calculation, review constraints

---

## Troubleshooting

### "No models trained"
- Models are trained fresh for each test
- This is normal, wait for training to complete

### "Insufficient data for spec"
- Some specs don't have enough historical data
- Minimum 6 samples required for backtest
- These specs will be skipped

### "No common specs found"
- Check if September data exists
- Verify data file is complete

---

## Questions?

Check the detailed reports in the generated `.txt` files for more insights.
