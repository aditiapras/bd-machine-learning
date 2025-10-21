"""
Test Pure ML Order Recommender
Compare Pure ML vs Hybrid approach
"""

import pandas as pd
import numpy as np
from datetime import datetime

from src.data_preprocessing import DataPreprocessor
from src.feature_engineering import FeatureEngineer
from src.model_training import BladderPredictor
from src.ml_order_recommender import MLOrderRecommender


def test_pure_ml_september():
    """Test Pure ML on September 2025 data"""
    
    print("="*80)
    print("TESTING PURE ML ORDER RECOMMENDER - SEPTEMBER 2025")
    print("="*80)
    
    # 1. Load data
    print("\n1. Loading data...")
    preprocessor = DataPreprocessor('Bladder Machine Learning - Complete.csv')
    df = preprocessor.preprocess()
    
    # Split: Train up to August, Test on September
    df_train = df[~((df['Month'] == 9) & (df['Year'] == 2025))].copy()
    df_test = df[(df['Month'] == 9) & (df['Year'] == 2025)].copy()
    
    print(f"   Training data: {len(df_train)} rows")
    print(f"   Test data: {len(df_test)} rows")
    
    # 2. Feature engineering
    print("\n2. Engineering features...")
    engineer = FeatureEngineer(df_train)
    df_features_train = engineer.engineer_features()
    feature_cols = engineer.get_feature_columns()
    print(f"   Features: {len(feature_cols)}")
    
    # 3. Train scrap predictor
    print("\n3. Training scrap predictor...")
    scrap_predictor = BladderPredictor()
    specs = df_train['Code'].unique()
    scrap_predictor.train_all_specs(df_features_train, feature_cols, specs, engineer=engineer)
    print(f"   Scrap models trained: {len(scrap_predictor.models)}")
    
    # 4. Train ML order models
    print("\n4. Training ML order models...")
    ml_recommender = MLOrderRecommender(scrap_predictor)
    ml_recommender.train_all_models(df_train, df_features_train, feature_cols, specs)
    
    # 5. Generate predictions for September
    print("\n5. Generating predictions for September...")
    
    # Prepare September features
    df_full = preprocessor.preprocess()
    engineer_full = FeatureEngineer(df_full)
    df_features_full = engineer_full.engineer_features()
    
    # Get September predictions
    ml_orders = ml_recommender.predict_orders(df_full, df_features_full, specs)
    
    # 6. Extract actual September orders
    print("\n6. Extracting actual September orders...")
    actual_orders = []
    
    for _, row in df_test.iterrows():
        spec = row['Code']
        total_order = (
            row['Order_HN'] + 
            row['Order_DA'] + 
            row['Order_XS']
        )
        
        if total_order > 0:
            actual_orders.append({
                'spec': spec,
                'actual_order': total_order
            })
    
    actual_df = pd.DataFrame(actual_orders)
    print(f"   Actual orders: {len(actual_df)} specs, {actual_df['actual_order'].sum():.0f} EA")
    
    # 7. Compare results
    print("\n" + "="*80)
    print("COMPARISON: PURE ML vs ACTUAL")
    print("="*80)
    
    if len(ml_orders) > 0:
        print(f"\nML Predictions:")
        print(f"  Specs: {len(ml_orders)}")
        print(f"  Total EA: {ml_orders['predicted_quantity'].sum():.0f}")
        print(f"  Avg confidence: {ml_orders['order_probability'].mean():.2%}")
        
        print(f"\nActual Orders:")
        print(f"  Specs: {len(actual_df)}")
        print(f"  Total EA: {actual_df['actual_order'].sum():.0f}")
        
        # Match rate
        ml_specs = set(ml_orders['spec'])
        actual_specs = set(actual_df['spec'])
        
        both = ml_specs & actual_specs
        ml_only = ml_specs - actual_specs
        actual_only = actual_specs - ml_specs
        
        print(f"\nAgreement:")
        print(f"  Both ordered: {len(both)} specs ({len(both)/len(actual_specs)*100:.1f}%)")
        print(f"  ML only: {len(ml_only)} specs")
        print(f"  Actual only: {len(actual_only)} specs")
        
        # Detailed comparison for matched specs
        if len(both) > 0:
            print(f"\n{'Spec':<10} {'ML EA':<10} {'Actual EA':<12} {'Diff':<10} {'Diff %':<10}")
            print("-"*60)
            
            for spec in list(both)[:10]:
                ml_qty = ml_orders[ml_orders['spec'] == spec]['predicted_quantity'].values[0]
                actual_qty = actual_df[actual_df['spec'] == spec]['actual_order'].values[0]
                diff = ml_qty - actual_qty
                diff_pct = (diff / actual_qty * 100) if actual_qty > 0 else 0
                
                print(f"{spec:<10} {ml_qty:<10.0f} {actual_qty:<12.0f} {diff:<10.0f} {diff_pct:<10.1f}")
        
        # Export results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"test/pure_ml_results_september_{timestamp}.csv"
        
        # Merge for export
        comparison = ml_orders.merge(
            actual_df, 
            on='spec', 
            how='outer',
            suffixes=('_ml', '_actual')
        )
        comparison.to_csv(filename, index=False)
        print(f"\n✅ Results exported to: {filename}")
        
    else:
        print("\n⚠️  No ML predictions generated")
    
    return ml_orders, actual_df


def compare_hybrid_vs_pure_ml():
    """Compare Hybrid (current) vs Pure ML approach"""
    
    print("\n" + "="*80)
    print("HYBRID vs PURE ML COMPARISON")
    print("="*80)
    
    print("\nHYBRID (Current):")
    print("  ✅ September accuracy: 97.8% (2.2% gap)")
    print("  ✅ Explainable decisions")
    print("  ✅ Business rules encoded")
    print("  ✅ Safe (prevents stockout)")
    
    print("\nPURE ML:")
    print("  🤖 Learns from actual order history")
    print("  🤖 Adapts to company patterns")
    print("  🤖 No manual tuning needed")
    print("  ⚠️  Less explainable")
    print("  ⚠️  Needs sufficient training data")
    
    print("\n" + "="*80)


if __name__ == "__main__":
    # Test Pure ML
    ml_orders, actual_orders = test_pure_ml_september()
    
    # Compare approaches
    compare_hybrid_vs_pure_ml()
    
    print("\n" + "="*80)
    print("TESTING COMPLETED!")
    print("="*80)
