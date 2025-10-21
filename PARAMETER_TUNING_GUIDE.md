# Parameter Tuning Guide

Quick reference untuk menyesuaikan behavior sistem Bladder ML.

---

## 🎯 Current System Behavior

**Conservative Ordering Strategy:**
- ML recommends: 2 specs (1,092 EA)
- Actual orders: 29 specs (2,379 EA)
- Gap: 54% under-ordering

**Why Conservative?**
- Safety stock: 1.5 months minimum
- Minimum threshold: 0.5 box
- Ensemble: 70% ML + 30% MA
- Focus: Critical needs only

---

## 🔧 Tuning Options

### Option 1: Match Actual Ordering (Aggressive)

**Goal:** Increase agreement rate, order more specs

**File:** `src/order_recommender.py`

```python
# Line ~186
min_coverage_months = 2.0  # Change from 1.5 to 2.0

# Line ~122
min_order_threshold = 0.3  # Change from 0.5 to 0.3
```

**File:** `src/model_training.py`

```python
# Line ~207
ml_weight = 0.8  # Change from 0.7
ma_weight = 0.2  # Change from 0.3
```

**Expected Impact:**
- More specs recommended (2 → ~10-15 specs)
- Higher total EA (~1,092 → ~1,800 EA)
- Better agreement with actual orders
- Higher inventory levels

---

### Option 2: Moderate Approach (Balanced)

**Goal:** Balance between cost optimization and proactive ordering

**File:** `src/order_recommender.py`

```python
# Line ~186
min_coverage_months = 1.75  # Change from 1.5 to 1.75

# Line ~122
min_order_threshold = 0.4  # Change from 0.5 to 0.4
```

**Expected Impact:**
- Moderate increase in recommendations (2 → ~5-8 specs)
- Balanced inventory levels
- Still cost-effective
- Some proactive ordering

---

### Option 3: Very Conservative (Cost Optimization)

**Goal:** Minimize inventory, order only critical needs

**File:** `src/order_recommender.py`

```python
# Line ~186
min_coverage_months = 1.2  # Change from 1.5 to 1.2

# Line ~122
min_order_threshold = 0.7  # Change from 0.5 to 0.7
```

**Expected Impact:**
- Fewer recommendations (2 → ~1-2 specs)
- Minimal inventory
- Maximum cost savings
- Just-in-time ordering

---

## 📊 Parameter Impact Matrix

| Parameter | Current | Aggressive | Moderate | Conservative |
|-----------|---------|------------|----------|--------------|
| Safety Stock (months) | 1.5 | 2.0 | 1.75 | 1.2 |
| Min Threshold (box) | 0.5 | 0.3 | 0.4 | 0.7 |
| ML Weight | 0.7 | 0.8 | 0.75 | 0.6 |
| Expected Specs | 2 | 10-15 | 5-8 | 1-2 |
| Expected EA | 1,092 | 1,800 | 1,400 | 800 |
| Agreement Rate | 7% | 30-40% | 20-25% | 5% |
| Inventory Level | Low | High | Medium | Very Low |

---

## 🎓 When to Use Each Strategy

### Aggressive (Match Actual):
✅ When to use:
- Need to match historical patterns
- Proactive replenishment strategy
- Budget available for inventory
- Minimize stockout risk

❌ Avoid when:
- Cash flow is tight
- Storage space limited
- Cost optimization is priority

### Moderate (Balanced):
✅ When to use:
- Balance cost and availability
- Normal business operations
- Moderate risk tolerance
- Flexible budget

❌ Avoid when:
- Need extreme cost savings
- Or need maximum availability

### Conservative (Current):
✅ When to use:
- Cost optimization priority
- Limited budget
- Just-in-time strategy
- Low storage capacity

❌ Avoid when:
- Stockout risk is high
- Lead times are long
- Demand is volatile

---

## 🔍 How to Test Changes

### 1. Make Changes
Edit the parameters in the files mentioned above.

### 2. Retrain Models (if needed)
```bash
./venv/bin/python main.py
# Select option 3: Retrain Model
```

### 3. Test with Current Data
```bash
./venv/bin/python main.py
# Select option 1: Create Order
```

### 4. Run Backtest
```bash
./venv/bin/python test/run_all_tests.py
```

### 5. Review Results
Check:
- `test/order_comparison_report_*.txt`
- Agreement rate
- Total EA and boxes
- Specs recommended

---

## 📈 Advanced Tuning

### XGBoost Model Parameters

**File:** `src/model_training.py` (Line ~67)

```python
params = {
    'max_depth': 4,          # Tree depth (3-6)
    'learning_rate': 0.05,   # Learning rate (0.01-0.1)
    'n_estimators': 150,     # Trees (100-300)
    'min_child_weight': 3,   # Min samples (1-5)
    'gamma': 0.1,            # Regularization (0-0.5)
    'reg_alpha': 0.1,        # L1 (0-1)
    'reg_lambda': 1.0,       # L2 (0-2)
}
```

**Impact:**
- Higher `max_depth`: More complex patterns, risk overfitting
- Lower `learning_rate`: More stable, slower training
- More `n_estimators`: Better learning, longer training
- Higher `min_child_weight`: More regularization
- Higher `gamma`: More conservative predictions

### Ensemble Weights

**File:** `src/model_training.py` (Line ~207)

```python
# Current: 70% ML, 30% Moving Average
prediction = 0.7 * ml_prediction + 0.3 * ma_prediction

# More aggressive (trust ML more):
prediction = 0.8 * ml_prediction + 0.2 * ma_prediction

# More conservative (trust MA more):
prediction = 0.6 * ml_prediction + 0.4 * ma_prediction
```

---

## 🎯 Recommended Starting Point

### For Production Deployment:

**Start with Moderate Approach:**

```python
# order_recommender.py
min_coverage_months = 1.75
min_order_threshold = 0.4

# model_training.py
ml_weight = 0.75
ma_weight = 0.25
```

**Then adjust based on:**
1. First month results
2. Stockout incidents
3. Inventory costs
4. User feedback

---

## 📝 Change Log Template

Keep track of parameter changes:

```
Date: YYYY-MM-DD
Changed By: [Name]
Reason: [Why change was made]

Parameters Changed:
- min_coverage_months: 1.5 → 1.75
- min_order_threshold: 0.5 → 0.4

Expected Impact:
- More specs recommended
- Better agreement with actual

Actual Results (after 1 month):
- Specs recommended: [X]
- Agreement rate: [Y%]
- Stockouts: [Z]
- Inventory cost: [Amount]

Decision: Keep / Revert / Adjust further
```

---

## ⚠️ Important Notes

1. **Always test changes** with backtest before production
2. **Monitor for 1 month** before making further changes
3. **Document all changes** for future reference
4. **Keep backup** of working parameters
5. **Retrain models** after significant parameter changes

---

## 🚀 Quick Commands

```bash
# Retrain with new parameters
./venv/bin/python main.py
# Select: 3 (Retrain Model)

# Test recommendations
./venv/bin/python main.py
# Select: 1 (Create Order)

# Run full backtest
./venv/bin/python test/run_all_tests.py

# Check model performance
./venv/bin/python main.py
# Select: 2 (Model Performance)
```

---

**Last Updated:** October 21, 2025  
**System Version:** 2.0 (Improved)
