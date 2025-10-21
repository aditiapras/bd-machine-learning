"""
Generate October 2025 Order Plan
Based on data up to September 2025
"""

import pandas as pd
import numpy as np
from datetime import datetime

from src.data_preprocessing import DataPreprocessor
from src.feature_engineering import FeatureEngineer
from src.model_training import BladderPredictor
from src.order_recommender import OrderRecommender

print("="*80)
print("GENERATING OCTOBER 2025 ORDER PLAN")
print("="*80)

# 1. Load and prepare data
print("\n1. Loading data...")
preprocessor = DataPreprocessor('Bladder Machine Learning - Complete.csv')
df = preprocessor.preprocess()

# Use all data up to September
df_train = df.copy()
print(f"   Training data: {len(df_train)} rows")

# 2. Feature engineering
print("\n2. Engineering features...")
engineer = FeatureEngineer(df_train)
df_features = engineer.engineer_features()
feature_cols = engineer.get_feature_columns()
print(f"   Features created: {len(feature_cols)}")

# 3. Train models
print("\n3. Training models...")
predictor = BladderPredictor()
specs = df_train['Code'].unique()
predictor.train_all_specs(df_features, feature_cols, specs, engineer=engineer)
print(f"   Models trained: {len(predictor.models)} specs")

# 4. Generate recommendations
print("\n4. Generating order recommendations for October 2025...")
from src.constraint_optimizer import ConstraintOptimizer
optimizer = ConstraintOptimizer()
recommender = OrderRecommender(predictor, optimizer)

orders_df, summary = recommender.generate_order_recommendations(
    df_train,
    df_features,
    feature_cols,
    specs=None,
    include_safety_stock=True
)

print(f"\n   Recommendations generated: {len(orders_df)} specs")

# 5. Display results
if len(orders_df) > 0:
    print("\n" + "="*80)
    print("OCTOBER 2025 ORDER PLAN")
    print("="*80)
    
    print(f"\nOrder Month: October 2025")
    print(f"Expected Delivery: November 2025")
    print(f"Lead Time: 5-6 weeks")
    
    print(f"\nSummary:")
    print(f"  Total Specs: {summary['total_specs']}")
    print(f"  Total EA: {summary['total_ea']:,}")
    print(f"  Total Boxes: {summary['total_boxes']}")
    print(f"  Total Containers: {summary['total_containers_20ft']} x 20ft, {summary['total_containers_40ft']} x 40ft")
    
    # Group by maker
    print("\n" + "-"*80)
    print("BY MAKER")
    print("-"*80)
    
    for maker in ['DA', 'XS', 'HN']:
        maker_orders = orders_df[orders_df['maker'] == maker]
        if len(maker_orders) > 0:
            total_ea = maker_orders['total_ea_ordered'].sum()
            total_boxes = maker_orders['total_boxes_ordered'].sum()
            
            # Calculate containers
            if maker == 'DA':
                containers = int(np.ceil(total_boxes / 20))
            else:
                containers = int(np.ceil(total_boxes / 28))
            
            print(f"\n{maker}:")
            print(f"  Specs: {len(maker_orders)}")
            print(f"  Total EA: {int(total_ea):,}")
            print(f"  Total Boxes: {int(total_boxes)}")
            print(f"  Containers: {containers} x 20ft")
    
    # Detailed list
    print("\n" + "-"*80)
    print("DETAILED ORDER LIST")
    print("-"*80)
    print(f"\n{'Spec':<10} {'Maker':<6} {'Pred Scrap':<12} {'Stock':<10} {'Order EA':<10} {'Boxes':<8}")
    print("-"*80)
    
    # Sort by maker then by order quantity
    orders_sorted = orders_df.sort_values(['maker', 'total_ea_ordered'], ascending=[True, False])
    
    for _, row in orders_sorted.iterrows():
        print(f"{row['spec']:<10} {row['maker']:<6} {row['predicted_scrap']:<12.0f} {row['current_stock']:<10.0f} {row['total_ea_ordered']:<10.0f} {row['total_boxes_ordered']:<8.0f}")
    
    # Export to CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"order_plan_october_2025_{timestamp}.csv"
    
    # Prepare export data
    export_df = orders_df[[
        'spec', 'maker', 'predicted_scrap', 'current_stock', 
        'total_ea_ordered', 'total_boxes_ordered', 'capacity_per_box'
    ]].copy()
    
    export_df.columns = [
        'Spec', 'Maker', 'Predicted_Scrap_EA', 'Current_Stock_EA',
        'Order_EA', 'Order_Boxes', 'Capacity_Per_Box'
    ]
    
    export_df.to_csv(filename, index=False)
    print(f"\n" + "="*80)
    print(f"Order plan exported to: {filename}")
    print("="*80)
else:
    print("\nNo orders needed - all specs have sufficient stock")

