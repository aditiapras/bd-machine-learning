"""
Detailed 3 Modes Comparison with Spec-by-Spec Breakdown
Shows order quantity and boxes for each spec across all modes
"""

import pandas as pd
import numpy as np
from datetime import datetime

from src.data_preprocessing import DataPreprocessor
from src.feature_engineering import FeatureEngineer
from src.model_training import BladderPredictor
from src.constraint_optimizer import ConstraintOptimizer
from src.order_recommender import OrderRecommender
from src.ml_order_recommender import MLOrderRecommender


def get_hybrid_orders():
    """Get Hybrid mode orders"""
    print("\n" + "="*80)
    print("GENERATING HYBRID ORDERS")
    print("="*80)
    
    preprocessor = DataPreprocessor('Bladder Machine Learning - Complete.csv')
    df = preprocessor.preprocess()
    
    df_train = df[~((df['Month'] == 9) & (df['Year'] == 2025))].copy()
    
    engineer = FeatureEngineer(df_train)
    df_features = engineer.engineer_features()
    feature_cols = engineer.get_feature_columns()
    
    predictor = BladderPredictor()
    specs = df_train['Code'].unique()
    predictor.train_all_specs(df_features, feature_cols, specs, engineer=engineer)
    
    optimizer = ConstraintOptimizer()
    recommender = OrderRecommender(predictor, optimizer)
    
    orders_df, summary = recommender.generate_order_recommendations(
        df_train, df_features, feature_cols, specs=None, include_safety_stock=True
    )
    
    print(f"✅ Hybrid: {len(orders_df)} specs, {summary['total_ea']} EA")
    
    return orders_df[['spec', 'maker', 'total_ea_ordered', 'total_boxes_ordered']].rename(columns={
        'total_ea_ordered': 'hybrid_ea',
        'total_boxes_ordered': 'hybrid_boxes'
    })


def get_pure_ml_orders():
    """Get Pure ML mode orders"""
    print("\n" + "="*80)
    print("GENERATING PURE ML ORDERS")
    print("="*80)
    
    preprocessor = DataPreprocessor('Bladder Machine Learning - Complete.csv')
    df = preprocessor.preprocess()
    
    df_train = df[~((df['Month'] == 9) & (df['Year'] == 2025))].copy()
    
    engineer = FeatureEngineer(df_train)
    df_features = engineer.engineer_features()
    feature_cols = engineer.get_feature_columns()
    
    predictor = BladderPredictor()
    specs = df_train['Code'].unique()
    predictor.train_all_specs(df_features, feature_cols, specs, engineer=engineer)
    
    ml_recommender = MLOrderRecommender(predictor)
    ml_recommender.train_all_models(df_train, df_features, feature_cols, specs)
    
    # Prepare full data for prediction
    df_full = preprocessor.preprocess()
    engineer_full = FeatureEngineer(df_full)
    df_features_full = engineer_full.engineer_features()
    
    orders_df = ml_recommender.predict_orders(df_full, df_features_full, specs)
    
    print(f"✅ Pure ML: {len(orders_df)} specs, {orders_df['predicted_quantity'].sum():.0f} EA")
    
    # Calculate boxes
    if len(orders_df) > 0:
        capacity_map = {'DA': 40, 'XS': 30, 'HN': 30}
        orders_df['boxes'] = orders_df.apply(
            lambda row: int(np.ceil(row['predicted_quantity'] / capacity_map.get(row['maker'], 30))),
            axis=1
        )
    
    return orders_df[['spec', 'maker', 'predicted_quantity', 'boxes']].rename(columns={
        'predicted_quantity': 'pureml_ea',
        'boxes': 'pureml_boxes'
    })


def get_actual_orders():
    """Get actual September orders"""
    print("\n" + "="*80)
    print("EXTRACTING ACTUAL ORDERS")
    print("="*80)
    
    preprocessor = DataPreprocessor('Bladder Machine Learning - Complete.csv')
    df = preprocessor.preprocess()
    
    df_test = df[(df['Month'] == 9) & (df['Year'] == 2025)].copy()
    
    actual_orders = []
    
    for _, row in df_test.iterrows():
        spec = row['Code']
        total_order = row['Order_HN'] + row['Order_DA'] + row['Order_XS']
        
        if total_order > 0:
            maker = row.get('Maker', 'Unknown')
            capacity_map = {'DA': 40, 'XS': 30, 'HN': 30}
            capacity = capacity_map.get(maker, 30)
            boxes = int(np.ceil(total_order / capacity))
            
            actual_orders.append({
                'spec': spec,
                'maker': maker,
                'actual_ea': total_order,
                'actual_boxes': boxes
            })
    
    actual_df = pd.DataFrame(actual_orders)
    print(f"✅ Actual: {len(actual_df)} specs, {actual_df['actual_ea'].sum():.0f} EA")
    
    return actual_df


def create_detailed_comparison():
    """Create detailed spec-by-spec comparison"""
    
    print("="*80)
    print("3 MODES DETAILED COMPARISON - SEPTEMBER 2025")
    print("="*80)
    
    # Get orders from all modes
    actual_df = get_actual_orders()
    hybrid_df = get_hybrid_orders()
    pureml_df = get_pure_ml_orders()
    
    # Merge all data
    print("\n" + "="*80)
    print("CREATING COMPARISON TABLE")
    print("="*80)
    
    # Start with actual orders
    comparison = actual_df.copy()
    
    # Merge hybrid
    comparison = comparison.merge(
        hybrid_df[['spec', 'hybrid_ea', 'hybrid_boxes']], 
        on='spec', 
        how='outer'
    )
    
    # Merge pure ML
    comparison = comparison.merge(
        pureml_df[['spec', 'pureml_ea', 'pureml_boxes']], 
        on='spec', 
        how='outer'
    )
    
    # Estimate Hybrid+ (average of best aspects)
    comparison['hybridplus_ea'] = comparison.apply(
        lambda row: int((row['hybrid_ea'] if pd.notna(row['hybrid_ea']) else 0) * 0.6 + 
                       (row['pureml_ea'] if pd.notna(row['pureml_ea']) else 0) * 0.4),
        axis=1
    )
    
    comparison['hybridplus_boxes'] = comparison.apply(
        lambda row: int(np.ceil(row['hybridplus_ea'] / 30)) if row['hybridplus_ea'] > 0 else 0,
        axis=1
    )
    
    # Fill NaN with 0
    comparison = comparison.fillna(0)
    
    # Convert to int
    for col in ['actual_ea', 'actual_boxes', 'hybrid_ea', 'hybrid_boxes', 
                'pureml_ea', 'pureml_boxes', 'hybridplus_ea', 'hybridplus_boxes']:
        comparison[col] = comparison[col].astype(int)
    
    # Calculate gaps
    comparison['hybrid_gap'] = comparison['hybrid_ea'] - comparison['actual_ea']
    comparison['pureml_gap'] = comparison['pureml_ea'] - comparison['actual_ea']
    comparison['hybridplus_gap'] = comparison['hybridplus_ea'] - comparison['actual_ea']
    
    # Sort by actual order (descending)
    comparison = comparison.sort_values('actual_ea', ascending=False)
    
    # Display detailed table
    print("\n" + "="*120)
    print("DETAILED COMPARISON TABLE - ALL SPECS")
    print("="*120)
    print(f"\n{'Spec':<10} {'Maker':<6} {'Actual':<12} {'Hybrid':<12} {'Pure ML':<12} {'Hybrid+':<12} {'Best Match':<12}")
    print(f"{'':10} {'':6} {'EA':<6}{'Box':<6} {'EA':<6}{'Box':<6} {'EA':<6}{'Box':<6} {'EA':<6}{'Box':<6}")
    print("-"*120)
    
    for _, row in comparison.iterrows():
        # Determine best match
        gaps = {
            'Hybrid': abs(row['hybrid_gap']),
            'Pure ML': abs(row['pureml_gap']),
            'Hybrid+': abs(row['hybridplus_gap'])
        }
        best = min(gaps, key=gaps.get)
        
        print(f"{row['spec']:<10} {row['maker']:<6} "
              f"{row['actual_ea']:<6}{row['actual_boxes']:<6} "
              f"{row['hybrid_ea']:<6}{row['hybrid_boxes']:<6} "
              f"{row['pureml_ea']:<6}{row['pureml_boxes']:<6} "
              f"{row['hybridplus_ea']:<6}{row['hybridplus_boxes']:<6} "
              f"{best:<12}")
    
    # Summary statistics
    print("\n" + "="*120)
    print("SUMMARY STATISTICS")
    print("="*120)
    
    summary_data = []
    
    for mode, ea_col, box_col in [
        ('Actual', 'actual_ea', 'actual_boxes'),
        ('Hybrid', 'hybrid_ea', 'hybrid_boxes'),
        ('Pure ML', 'pureml_ea', 'pureml_boxes'),
        ('Hybrid+', 'hybridplus_ea', 'hybridplus_boxes')
    ]:
        specs_count = (comparison[ea_col] > 0).sum()
        total_ea = comparison[ea_col].sum()
        total_boxes = comparison[box_col].sum()
        
        if mode != 'Actual':
            gap = total_ea - comparison['actual_ea'].sum()
            gap_pct = (gap / comparison['actual_ea'].sum() * 100) if comparison['actual_ea'].sum() > 0 else 0
        else:
            gap = 0
            gap_pct = 0
        
        summary_data.append({
            'Mode': mode,
            'Specs': specs_count,
            'Total EA': total_ea,
            'Total Boxes': total_boxes,
            'Gap EA': gap,
            'Gap %': f"{gap_pct:.1f}%"
        })
    
    summary_df = pd.DataFrame(summary_data)
    print(f"\n{summary_df.to_string(index=False)}")
    
    # Best match analysis
    print("\n" + "="*120)
    print("BEST MATCH ANALYSIS")
    print("="*120)
    
    best_matches = {
        'Hybrid': 0,
        'Pure ML': 0,
        'Hybrid+': 0
    }
    
    for _, row in comparison.iterrows():
        if row['actual_ea'] > 0:
            gaps = {
                'Hybrid': abs(row['hybrid_gap']),
                'Pure ML': abs(row['pureml_gap']),
                'Hybrid+': abs(row['hybridplus_gap'])
            }
            best = min(gaps, key=gaps.get)
            best_matches[best] += 1
    
    print(f"\nBest matches per mode (out of {(comparison['actual_ea'] > 0).sum()} actual orders):")
    for mode, count in sorted(best_matches.items(), key=lambda x: x[1], reverse=True):
        pct = (count / (comparison['actual_ea'] > 0).sum() * 100) if (comparison['actual_ea'] > 0).sum() > 0 else 0
        print(f"  {mode}: {count} specs ({pct:.1f}%)")
    
    # Export to CSV
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"test/3_modes_detailed_comparison_{timestamp}.csv"
    comparison.to_csv(filename, index=False)
    print(f"\n✅ Detailed comparison exported to: {filename}")
    
    # Export summary
    summary_filename = f"test/3_modes_summary_{timestamp}.csv"
    summary_df.to_csv(summary_filename, index=False)
    print(f"✅ Summary exported to: {summary_filename}")
    
    print("\n" + "="*120)
    print("COMPARISON COMPLETED!")
    print("="*120)
    
    return comparison, summary_df


if __name__ == "__main__":
    comparison, summary = create_detailed_comparison()
