"""
Test script to verify all imports work correctly
Run this after installing dependencies to check setup
"""

import sys
import os

print("Testing imports...\n")

# Test standard libraries
print("✓ Standard libraries")

# Test third-party libraries
try:
    import pandas as pd
    print(f"✓ pandas {pd.__version__}")
except ImportError as e:
    print(f"✗ pandas - {e}")

try:
    import numpy as np
    print(f"✓ numpy {np.__version__}")
except ImportError as e:
    print(f"✗ numpy - {e}")

try:
    import xgboost as xgb
    print(f"✓ xgboost {xgb.__version__}")
except ImportError as e:
    print(f"✗ xgboost - {e}")

try:
    import sklearn
    print(f"✓ scikit-learn {sklearn.__version__}")
except ImportError as e:
    print(f"✗ scikit-learn - {e}")

try:
    import joblib
    print(f"✓ joblib {joblib.__version__}")
except ImportError as e:
    print(f"✗ joblib - {e}")

# Test custom modules
print("\n✓ Custom modules")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from src.data_preprocessing import DataPreprocessor
    print("✓ data_preprocessing")
except ImportError as e:
    print(f"✗ data_preprocessing - {e}")

try:
    from src.feature_engineering import FeatureEngineer
    print("✓ feature_engineering")
except ImportError as e:
    print(f"✗ feature_engineering - {e}")

try:
    from src.model_training import BladderPredictor
    print("✓ model_training")
except ImportError as e:
    print(f"✗ model_training - {e}")

try:
    from src.constraint_optimizer import ConstraintOptimizer
    print("✓ constraint_optimizer")
except ImportError as e:
    print(f"✗ constraint_optimizer - {e}")

try:
    from src.order_recommender import OrderRecommender
    print("✓ order_recommender")
except ImportError as e:
    print(f"✗ order_recommender - {e}")

# Check data file
print("\n✓ Data file")
data_file = "Bladder Machine Learning - Complete.csv"
if os.path.exists(data_file):
    print(f"✓ {data_file} found")
else:
    print(f"✗ {data_file} not found")

print("\n" + "="*60)
print("Import test completed!")
print("="*60)
print("\nIf all imports show ✓, you're ready to run the application.")
print("Run: python3 main.py")
