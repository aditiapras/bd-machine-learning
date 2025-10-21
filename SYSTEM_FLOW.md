# System Flow Diagram

## 📊 Overall System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    BLADDER ML SYSTEM                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                  │
├─────────────────────────────────────────────────────────────────┤
│  • Bladder Machine Learning - Complete.csv                       │
│  • Historical data: Jan 2024 - Sept 2025                         │
│  • 1681 records, multiple specs, 3 makers (DA/XS/HN)            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  PREPROCESSING LAYER                             │
├─────────────────────────────────────────────────────────────────┤
│  1. Load CSV data                                                │
│  2. Clean missing values                                         │
│  3. Parse ETA dates                                              │
│  4. Calculate onboarding stock                                   │
│  5. Rename & normalize columns                                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│               FEATURE ENGINEERING LAYER                          │
├─────────────────────────────────────────────────────────────────┤
│  • Time features (Month_Sin, Month_Cos, Quarter)                │
│  • Lag features (1, 2, 3 months)                                 │
│  • Rolling statistics (3, 6 months)                              │
│  • Ratio features (scrap rate, stock coverage)                   │
│  • Maker features (one-hot encoding, capacity)                   │
│  • Trend features (growth rate, cumulative)                      │
│  → Total: 30+ features per spec                                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    MODEL LAYER                                   │
├─────────────────────────────────────────────────────────────────┤
│  XGBoost Regressor (per spec)                                    │
│  ├─ Training: 80% data (time-based split)                        │
│  ├─ Testing: 20% data (latest months)                            │
│  ├─ Evaluation: RMSE, MAE, R², MAPE                              │
│  └─ Prediction: Next month scrap                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              RECOMMENDATION LAYER                                │
├─────────────────────────────────────────────────────────────────┤
│  1. Predict scrap untuk next month                               │
│  2. Calculate net requirement:                                   │
│     Net = Predicted - Stock - Onboarding + Safety                │
│  3. Apply container constraints                                  │
│  4. Optimize order quantity                                      │
│  5. Generate order plan                                          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    OUTPUT LAYER                                  │
├─────────────────────────────────────────────────────────────────┤
│  • Detailed order report                                         │
│  • Container allocation                                          │
│  • Summary by maker                                              │
│  • CSV export                                                    │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Order Creation Flow

```
START
  │
  ├─► Load Historical Data
  │   └─► Jan 2024 - Sept 2025
  │
  ├─► Preprocess Data
  │   ├─► Clean missing values
  │   ├─► Parse dates
  │   └─► Calculate onboarding stock
  │
  ├─► Engineer Features
  │   ├─► Time features
  │   ├─► Lag features
  │   ├─► Rolling features
  │   └─► Ratio features
  │
  ├─► Load/Train Models
  │   ├─► Check if models exist
  │   ├─► Load existing models OR
  │   └─► Train new models
  │
  ├─► Predict Next Month
  │   ├─► For each spec:
  │   │   ├─► Get latest data
  │   │   ├─► Prepare features
  │   │   └─► Predict scrap
  │   │
  │   └─► Calculate requirements:
  │       ├─► Current stock
  │       ├─► Onboarding qty
  │       ├─► Safety stock (20%)
  │       └─► Net requirement
  │
  ├─► Optimize Orders
  │   ├─► For each spec needing order:
  │   │   ├─► Get maker
  │   │   ├─► Get capacity per box
  │   │   ├─► Calculate boxes needed
  │   │   └─► Apply container constraints:
  │   │       ├─► DA: 20/44/64 boxes
  │   │       ├─► XS: 28/56/84 boxes
  │   │       └─► HN: Flexible
  │   │
  │   └─► Generate container plan
  │
  ├─► Generate Report
  │   ├─► Summary statistics
  │   ├─► By maker breakdown
  │   └─► Detailed order list
  │
  └─► Export (Optional)
      └─► CSV file with timestamp
  
END
```

---

## 🧮 Calculation Flow

### Stock Calculation
```
Available Stock = Current Stock + Onboarding Qty (if Is Onboarding = TRUE)
                                 └─► 0 (if Is Onboarding = FALSE)
```

### Requirement Calculation
```
Predicted Scrap (next month)
    │
    ├─► From XGBoost model
    └─► Based on historical patterns

Net Requirement = Predicted Scrap - Available Stock + Safety Stock
                                                       │
                                                       └─► 20% of Predicted
```

### Order Quantity Calculation
```
Order Quantity (EA) = max(0, Net Requirement)
                      │
                      └─► Only order if positive

Boxes Needed = ceil(Order Quantity / Capacity per Box)
               │
               └─► Always round up (full box only)

Container Optimization:
├─► DA: Find smallest valid quantity ≥ Boxes Needed
│   Options: 20, 44, 64, or multiples
│
├─► XS: Find smallest valid quantity ≥ Boxes Needed
│   Options: 28, 56, 84, or multiples
│
└─► HN: Flexible, use most efficient combination
    Options: 28, 56, or any combination

Final Order = Total Boxes × Capacity per Box
```

---

## 🎯 Constraint Logic Flow

```
Input: Boxes Needed, Maker
  │
  ├─► Is Maker = HN?
  │   │
  │   YES ─► Flexible Mode
  │   │      ├─► Use 40ft containers (56 boxes)
  │   │      ├─► Use 20ft for remainder if needed
  │   │      └─► Return actual boxes needed
  │   │
  │   NO ─► Strict Mode (DA or XS)
  │          │
  │          ├─► Get valid quantities for maker
  │          │   ├─► DA: [20, 44, 64]
  │          │   └─► XS: [28, 56, 84]
  │          │
  │          ├─► Find smallest valid ≥ Boxes Needed
  │          │   │
  │          │   ├─► Found? Use it
  │          │   └─► Not found? Use multiples of largest
  │          │
  │          └─► Calculate container combination
  │              ├─► Single 20ft
  │              ├─► Single 40ft
  │              ├─► Combo 20ft + 40ft
  │              └─► Multiple containers
  │
  └─► Output: Container Plan
      ├─► Number of 20ft containers
      ├─► Number of 40ft containers
      ├─► Total boxes
      └─► Total EA
```

---

## 📈 Model Training Flow

```
For each spec:
  │
  ├─► Check data availability
  │   ├─► < 10 samples? Skip
  │   └─► ≥ 10 samples? Continue
  │
  ├─► Prepare features
  │   ├─► Filter data for this spec
  │   ├─► Sort by time
  │   ├─► Create lag features
  │   ├─► Create rolling features
  │   └─► Create trend features
  │
  ├─► Split data (time-based)
  │   ├─► Training: First 80%
  │   └─► Testing: Last 20%
  │
  ├─► Train XGBoost
  │   ├─► Objective: reg:squarederror
  │   ├─► Max depth: 6
  │   ├─► Learning rate: 0.1
  │   ├─► N estimators: 100
  │   └─► Fit model
  │
  ├─► Evaluate
  │   ├─► Predict on test set
  │   ├─► Calculate RMSE
  │   ├─► Calculate MAE
  │   ├─► Calculate R²
  │   └─► Calculate MAPE
  │
  ├─► Save model
  │   ├─► Save to models/trained_models/
  │   └─► Save metrics to CSV
  │
  └─► Feature importance
      └─► Identify top features
```

---

## 🔍 Prediction Flow (Next Month)

```
Input: Spec, Current Data, Next Month/Year
  │
  ├─► Load trained model for spec
  │
  ├─► Get latest data for spec
  │   └─► Last row from historical data
  │
  ├─► Prepare features for next month
  │   ├─► Update time features
  │   │   ├─► Month = next_month
  │   │   ├─► $Month\_Sin = \sin(2\pi \times \frac{month}{12})$
  │   │   ├─► $Month\_Cos = \cos(2\pi \times \frac{month}{12})$
  │   │   └─► Quarter = calculated
  │   │
  │   ├─► Update lag features
  │   │   ├─► Lag_1 = current month scrap
  │   │   ├─► Lag_2 = previous month scrap
  │   │   └─► Lag_3 = 2 months ago scrap
  │   │
  │   ├─► Update rolling features
  │   │   ├─► Rolling_Mean_3 = mean of last 3 months
  │   │   ├─► Rolling_Std_3 = std of last 3 months
  │   │   └─► Similar for 6 months
  │   │
  │   └─► Keep other features
  │       ├─► Prod_Qty (from latest)
  │       ├─► Cycle (from latest)
  │       ├─► Maker features (from latest)
  │       └─► Capacity features (from latest)
  │
  ├─► Predict using model
  │   └─► prediction = model.predict(features)
  │
  ├─► Ensure non-negative
  │   └─► prediction = max(0, prediction)
  │
  └─► Return predicted scrap for next month
```

---

## 💾 Data Flow

```
CSV File
  │
  ├─► DataPreprocessor
  │   ├─► Load
  │   ├─► Clean
  │   └─► Transform
  │       └─► DataFrame (cleaned)
  │
  ├─► FeatureEngineer
  │   ├─► Add time features
  │   ├─► Add lag features
  │   ├─► Add rolling features
  │   └─► Add ratio features
  │       └─► DataFrame (with features)
  │
  ├─► BladderPredictor
  │   ├─► Train models
  │   ├─► Save models (.pkl)
  │   └─► Save metrics (.csv)
  │       └─► Trained models
  │
  ├─► OrderRecommender
  │   ├─► Predict requirements
  │   └─► Generate recommendations
  │       └─► DataFrame (orders)
  │
  └─► Output
      ├─► Console report
      └─► CSV export (optional)
```

---

## 🎮 CLI Menu Flow

```
Main Menu
  │
  ├─► [1] Create Order
  │   ├─► Load data
  │   ├─► Load/train models
  │   ├─► Generate predictions
  │   ├─► Apply constraints
  │   ├─► Display report
  │   └─► Export CSV? (optional)
  │
  ├─► [2] Model Performance
  │   ├─► Load metrics
  │   ├─► Display overall stats
  │   ├─► Show top 10 best
  │   ├─► Show top 10 worst
  │   └─► Show distribution
  │
  ├─► [3] Retrain Model
  │   ├─► Confirm action
  │   ├─► Load data
  │   ├─► Train all specs
  │   ├─► Save models
  │   └─► Display results
  │
  └─► [4] Exit
      └─► Goodbye!
```

---

## 🔐 Validation Points

### Data Validation
- ✓ CSV file exists
- ✓ Required columns present
- ✓ Date format valid
- ✓ Numeric values valid

### Model Validation
- ✓ Sufficient data (≥10 samples)
- ✓ Features not all zero
- ✓ Model converged
- ✓ Predictions non-negative

### Constraint Validation
- ✓ Maker is valid (DA/XS/HN)
- ✓ Capacity > 0
- ✓ Container rules followed
- ✓ Full box requirement met

### Order Validation
- ✓ Net requirement calculated correctly
- ✓ Stock considered
- ✓ Onboarding considered
- ✓ Safety stock added
- ✓ Container optimization applied

---

## 📊 Performance Metrics

### Model Metrics
```
RMSE (Root Mean Square Error)
  └─► Lower is better
  └─► Measures average prediction error

MAE (Mean Absolute Error)
  └─► Lower is better
  └─► Average absolute difference

R² (R-Squared)
  └─► Higher is better (0 to 1)
  └─► Proportion of variance explained
  └─► > 0.8: Excellent
  └─► 0.6-0.8: Good
  └─► 0.4-0.6: Fair
  └─► < 0.4: Poor

MAPE (Mean Absolute Percentage Error)
  └─► Lower is better
  └─► Percentage error
```

### System Performance
- Data loading: < 1 second
- Feature engineering: < 2 seconds
- Model training (all specs): 2-5 minutes
- Prediction (all specs): < 5 seconds
- Order generation: < 1 second

---

This flow diagram provides a complete overview of how the system works from data input to order output.
