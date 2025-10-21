# Testing Guide - Bladder ML

## Overview

Sistem Bladder ML dilengkapi dengan comprehensive testing suite untuk validasi akurasi model dan order recommendations.

---

## Testing Components

### 1. Backtest September 2025
**File:** `test/backtest_september.py`

**Tujuan:** Validasi akurasi prediksi scrap

**Metodologi:**
1. Train model dengan data **Jan 2024 - Aug 2025**
2. Predict scrap untuk **September 2025**
3. Compare dengan **actual scrap September 2025**
4. Calculate accuracy metrics

**Metrics:**
- **RMSE** (Root Mean Square Error) - EA
- **MAE** (Mean Absolute Error) - EA
- **MAPE** (Mean Absolute Percentage Error) - %
- **R²** (R-Squared) - 0 to 1
- **Box MAE** - Average box error
- **Box Accuracy** - % perfect box predictions

**Run:**
```bash
python3 test/backtest_september.py
```

---

### 2. Order Comparison September 2025
**File:** `test/compare_orders_september.py`

**Tujuan:** Validasi order recommendations vs actual orders

**Metodologi:**
1. Train model dengan data sampai Agustus 2025
2. Generate ML order recommendations untuk September
3. Extract actual orders dari September data
4. Compare ML vs Actual

**Metrics:**
- **Agreement Rate** - % specs yang both ordered
- **EA Comparison** - MAE, MAPE, RMSE
- **Box Comparison** - MAE, MAPE, RMSE
- **Perfect Matches** - Exact quantity matches

**Categories:**
- **Both ordered** - ML recommended AND actual ordered
- **ML only** - ML recommended but NOT ordered
- **Actual only** - Ordered but ML didn't recommend

**Run:**
```bash
python3 test/compare_orders_september.py
```

---

### 3. Run All Tests
**File:** `test/run_all_tests.py`

**Tujuan:** Run semua tests sekaligus

**Run:**
```bash
python3 test/run_all_tests.py
```

---

## Output Files

### Backtest Results
1. **`backtest_september_results_YYYYMMDD_HHMMSS.csv`**
   - Detailed results per spec
   - Columns: spec, maker, actual_scrap, predicted_scrap, error, pct_error, boxes, etc.

2. **`backtest_september_summary_YYYYMMDD_HHMMSS.txt`**
   - Overall performance metrics
   - Performance by maker
   - Top 10 best predictions
   - Top 10 worst predictions
   - Error distribution

### Order Comparison Results
1. **`order_comparison_september_YYYYMMDD_HHMMSS.csv`**
   - Detailed comparison per spec
   - Columns: spec, maker, ml_order, actual_order, difference, match_status, etc.

2. **`order_comparison_report_YYYYMMDD_HHMMSS.txt`**
   - Overall statistics
   - Agreement rate
   - EA and box comparison
   - Detailed comparison
   - ML only / Actual only lists

---

## Interpreting Results

### Backtest Metrics

#### RMSE (Root Mean Square Error)
```
Lower is better
Unit: EA (bladder)

Excellent: < 30 EA
Good: 30-50 EA
Fair: 50-100 EA
Poor: > 100 EA
```

#### MAPE (Mean Absolute Percentage Error)
```
Lower is better
Unit: Percentage

Excellent: < 10%
Good: 10-20%
Fair: 20-30%
Poor: > 30%
```

#### R² (R-Squared)
```
Higher is better
Range: 0 to 1

Excellent: > 0.8
Good: 0.6-0.8
Fair: 0.4-0.6
Poor: < 0.4
```

#### Box Accuracy
```
Higher is better
Unit: Percentage

Excellent: > 80%
Good: 60-80%
Fair: 40-60%
Poor: < 40%
```

---

### Order Comparison Metrics

#### Agreement Rate
```
Percentage of specs yang both ML and actual ordered

High: > 80% - ML captures most decisions
Medium: 60-80% - ML misses some specs
Low: < 60% - Significant difference
```

#### EA/Box MAE
```
Average difference in quantity/boxes

Good: < 20% of average order size
Fair: 20-40% of average order size
Poor: > 40% of average order size
```

---

## Example Results Interpretation

### Scenario 1: Good Model
```
RMSE: 35 EA
MAPE: 15%
R²: 0.75
Box Accuracy: 75%
Agreement Rate: 82%
```

**Interpretation:**
✅ Model is performing well
✅ Predictions are reliable
✅ Order recommendations align with actual decisions
→ **Action:** Deploy to production, monitor performance

---

### Scenario 2: Model Needs Improvement
```
RMSE: 120 EA
MAPE: 35%
R²: 0.35
Box Accuracy: 45%
Agreement Rate: 55%
```

**Interpretation:**
❌ Model predictions are not accurate
❌ Order recommendations don't match actual
→ **Action:** 
- Add more features
- Collect more historical data
- Review feature engineering
- Consider different model parameters

---

### Scenario 3: Good Predictions, Poor Agreement
```
RMSE: 40 EA
MAPE: 18%
R²: 0.72
Box Accuracy: 70%
Agreement Rate: 50%
```

**Interpretation:**
✅ Predictions are accurate
❌ Order decisions don't match
→ **Action:**
- Review safety stock calculation
- Adjust minimum coverage (currently 1.5 months)
- Check constraint logic
- Understand actual ordering criteria

---

## Common Issues & Solutions

### Issue 1: High MAPE for specific specs
**Symptoms:** Some specs have >50% error

**Possible Causes:**
- Insufficient historical data
- Irregular patterns (seasonal, one-time events)
- Spec recently introduced

**Solutions:**
- Exclude specs with <12 months data
- Add seasonal features
- Use ensemble methods
- Manual review for new specs

---

### Issue 2: Low Agreement Rate
**Symptoms:** Many "ML only" or "Actual only" specs

**Possible Causes:**
- Safety stock too conservative/aggressive
- Missing business rules
- Budget constraints not modeled

**Solutions:**
- Adjust safety stock minimum (1.5 months)
- Add business rule filters
- Interview stakeholders for decision criteria
- Consider multi-objective optimization

---

### Issue 3: Box Predictions Off
**Symptoms:** EA predictions good but box predictions poor

**Possible Causes:**
- Capacity data incorrect
- Rounding issues
- Container constraints too strict

**Solutions:**
- Verify capacity per box data
- Review constraint logic
- Consider flexible container rules

---

## Performance Benchmarks

Based on September 2025 backtest:

### Target Metrics
- **Overall MAPE:** < 20%
- **Overall R²:** > 0.6
- **Box Accuracy:** > 70%
- **Agreement Rate:** > 75%

### By Maker
Different makers may have different accuracy:
- **DA:** Typically more predictable (manufacturing patterns)
- **XS:** Medium predictability
- **HN:** May be less predictable (flexible ordering)

---

## Continuous Improvement

### Monthly Review
1. Run backtest untuk bulan terbaru
2. Compare metrics dengan previous months
3. Identify degrading performance
4. Retrain if needed

### Quarterly Analysis
1. Analyze error patterns
2. Identify consistently poor specs
3. Review feature importance
4. Consider model updates

### Annual Review
1. Full model retraining
2. Feature engineering review
3. Constraint logic update
4. Business rule validation

---

## Testing Best Practices

### Before Production Deployment
✅ Run backtest untuk minimal 3 bulan
✅ Achieve target metrics
✅ Review by domain experts
✅ Validate constraint logic
✅ Test edge cases

### After Deployment
✅ Monitor monthly performance
✅ Compare predictions vs actuals
✅ Track agreement rate
✅ Collect feedback
✅ Iterate and improve

---

## Questions to Ask

### After Backtest
1. Which specs have consistently good predictions?
2. Which specs are problematic?
3. Is there a pattern in errors (by maker, by season)?
4. Are box predictions acceptable?
5. Is R² above threshold?

### After Order Comparison
1. Why are some specs "ML only"?
2. Why are some specs "Actual only"?
3. Is safety stock calculation appropriate?
4. Are container constraints correct?
5. Do we need additional business rules?

---

## Next Steps

Based on test results:

### If Results are Good (>75% accuracy)
1. ✅ Deploy to production
2. ✅ Set up monitoring
3. ✅ Schedule monthly reviews
4. ✅ Document learnings

### If Results are Fair (60-75% accuracy)
1. ⚠️ Review feature engineering
2. ⚠️ Adjust safety stock logic
3. ⚠️ Collect more data
4. ⚠️ Consider model tuning

### If Results are Poor (<60% accuracy)
1. ❌ Do NOT deploy yet
2. ❌ Deep dive into data quality
3. ❌ Review business logic
4. ❌ Consider alternative approaches

---

## Support

For detailed analysis of test results, review:
1. Generated CSV files for raw data
2. Generated TXT files for summaries
3. `test/README.md` for detailed documentation
4. Console output for immediate feedback

---

**Remember:** Testing is not a one-time activity. Continuous monitoring and improvement are key to maintaining model accuracy over time.
