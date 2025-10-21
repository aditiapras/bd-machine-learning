"""
Compare Order Recommendations vs Actual Orders - September 2025
Membandingkan rekomendasi order ML dengan actual order yang dibuat
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import numpy as np
from datetime import datetime

from src.data_preprocessing import DataPreprocessor
from src.feature_engineering import FeatureEngineer
from src.model_training import BladderPredictor
from src.constraint_optimizer import ConstraintOptimizer
from src.order_recommender import OrderRecommender


class OrderComparison:
    """Compare ML recommendations vs actual orders"""
    
    def __init__(self, data_path: str):
        self.data_path = data_path
        self.test_month = 9
        self.test_year = 2025
        
        # Components
        self.preprocessor = None
        self.engineer = None
        self.predictor = None
        self.optimizer = None
        self.recommender = None
        
        # Data
        self.df_train = None
        self.df_test = None
        self.df_train_features = None
        self.feature_cols = None
        
        # Results
        self.ml_orders = None
        self.actual_orders = None
        self.comparison = None
    
    def prepare_data(self):
        """Prepare data untuk comparison"""
        print("\n" + "="*80)
        print("PREPARING DATA")
        print("="*80)
        
        # Load data
        self.preprocessor = DataPreprocessor(self.data_path)
        df_full = self.preprocessor.preprocess()
        
        # Split: Training (sampai Agustus), Test (September)
        self.df_train = df_full[
            ~((df_full['Month'] == self.test_month) & 
              (df_full['Year'] == self.test_year))
        ].copy()
        
        self.df_test = df_full[
            (df_full['Month'] == self.test_month) & 
            (df_full['Year'] == self.test_year)
        ].copy()
        
        # Feature engineering
        self.engineer = FeatureEngineer(self.df_train)
        self.df_train_features = self.engineer.engineer_features()
        self.feature_cols = self.engineer.get_feature_columns()
        
        print(f"Training data: {len(self.df_train)} rows")
        print(f"Test data: {len(self.df_test)} rows")
    
    def train_models(self):
        """Train models"""
        print("\n" + "="*80)
        print("TRAINING MODELS")
        print("="*80)
        
        self.predictor = BladderPredictor(model_dir="test/models_order_comparison")
        
        # Get specs dari test data
        test_specs = self.df_test['Code'].unique().tolist()
        
        # Train
        self.predictor.train_all_specs(
            self.df_train_features,
            self.feature_cols,
            specs=test_specs,
            min_samples=6
        )
        
        print(f"Models trained: {len(self.predictor.models)} specs")
    
    def generate_ml_recommendations(self):
        """Generate ML order recommendations"""
        print("\n" + "="*80)
        print("GENERATING ML ORDER RECOMMENDATIONS")
        print("="*80)
        
        # Initialize optimizer and recommender
        self.optimizer = ConstraintOptimizer()
        self.recommender = OrderRecommender(self.predictor, self.optimizer)
        
        # Generate recommendations
        orders_df, summary = self.recommender.generate_order_recommendations(
            self.df_train,
            self.df_train_features,
            self.feature_cols,
            include_safety_stock=True
        )
        
        self.ml_orders = orders_df
        
        print(f"\nML Recommendations generated: {len(orders_df)} specs")
        
        return orders_df
    
    def extract_actual_orders(self):
        """Extract actual orders dari September data"""
        print("\n" + "="*80)
        print("EXTRACTING ACTUAL ORDERS (September 2025)")
        print("="*80)
        
        actual_orders = []
        
        for _, row in self.df_test.iterrows():
            spec = row['Code']
            maker = row['Maker']
            
            # Get actual orders
            order_hn = row['Order_HN']
            order_da = row['Order_DA']
            order_xs = row['Order_XS']
            total_order = row['Total_Order']
            
            # Skip if no order
            if total_order == 0:
                continue
            
            # Get capacity
            capacity = row[f'Capa_{maker}'] if pd.notna(maker) else 0
            
            # Calculate boxes
            boxes = np.ceil(total_order / capacity) if capacity > 0 else 0
            
            actual_orders.append({
                'spec': spec,
                'maker': maker,
                'actual_order_ea': total_order,
                'actual_order_boxes': int(boxes),
                'capacity_per_box': capacity,
                'order_hn': order_hn,
                'order_da': order_da,
                'order_xs': order_xs
            })
        
        self.actual_orders = pd.DataFrame(actual_orders)
        
        print(f"\nActual orders extracted: {len(self.actual_orders)} specs")
        
        return self.actual_orders
    
    def compare_orders(self):
        """Compare ML recommendations vs actual orders"""
        print("\n" + "="*80)
        print("COMPARING ORDERS")
        print("="*80)
        
        if self.ml_orders is None or len(self.ml_orders) == 0:
            print("No ML recommendations available")
            return None
        
        if self.actual_orders is None or len(self.actual_orders) == 0:
            print("No actual orders available")
            return None
        
        # Merge ML and actual
        comparison = pd.merge(
            self.ml_orders[['spec', 'maker', 'predicted_need_ea', 'total_boxes_ordered', 
                           'total_ea_ordered', 'capacity_per_box']],
            self.actual_orders[['spec', 'actual_order_ea', 'actual_order_boxes']],
            on='spec',
            how='outer',
            indicator=True
        )
        
        # Fill NaN
        comparison['predicted_need_ea'] = comparison['predicted_need_ea'].fillna(0)
        comparison['total_boxes_ordered'] = comparison['total_boxes_ordered'].fillna(0)
        comparison['total_ea_ordered'] = comparison['total_ea_ordered'].fillna(0)
        comparison['actual_order_ea'] = comparison['actual_order_ea'].fillna(0)
        comparison['actual_order_boxes'] = comparison['actual_order_boxes'].fillna(0)
        
        # Calculate differences
        comparison['ea_diff'] = comparison['total_ea_ordered'] - comparison['actual_order_ea']
        comparison['ea_diff_pct'] = np.where(
            comparison['actual_order_ea'] > 0,
            (comparison['ea_diff'] / comparison['actual_order_ea']) * 100,
            0
        )
        
        comparison['box_diff'] = comparison['total_boxes_ordered'] - comparison['actual_order_boxes']
        comparison['box_diff_pct'] = np.where(
            comparison['actual_order_boxes'] > 0,
            (comparison['box_diff'] / comparison['actual_order_boxes']) * 100,
            0
        )
        
        # Categorize
        comparison['match_status'] = comparison['_merge'].map({
            'both': 'Both ordered',
            'left_only': 'ML only',
            'right_only': 'Actual only'
        })
        
        self.comparison = comparison
        
        print(f"\nComparison completed: {len(comparison)} specs")
        
        return comparison
    
    def calculate_comparison_metrics(self):
        """Calculate comparison metrics"""
        if self.comparison is None:
            print("No comparison data available")
            return None
        
        comp = self.comparison
        
        # Filter only specs yang both ordered
        both_ordered = comp[comp['match_status'] == 'Both ordered'].copy()
        
        if len(both_ordered) == 0:
            print("No specs ordered by both ML and actual")
            return None
        
        # EA metrics
        ea_mae = both_ordered['ea_diff'].abs().mean()
        ea_mape = both_ordered['ea_diff_pct'].abs().mean()
        ea_rmse = np.sqrt((both_ordered['ea_diff'] ** 2).mean())
        
        # Box metrics
        box_mae = both_ordered['box_diff'].abs().mean()
        box_mape = both_ordered['box_diff_pct'].abs().mean()
        box_rmse = np.sqrt((both_ordered['box_diff'] ** 2).mean())
        
        # Perfect matches
        perfect_ea = len(both_ordered[both_ordered['ea_diff'] == 0])
        perfect_box = len(both_ordered[both_ordered['box_diff'] == 0])
        
        # Agreement rate
        ml_only = len(comp[comp['match_status'] == 'ML only'])
        actual_only = len(comp[comp['match_status'] == 'Actual only'])
        both = len(both_ordered)
        
        metrics = {
            'total_specs_compared': len(comp),
            'both_ordered': both,
            'ml_only': ml_only,
            'actual_only': actual_only,
            'agreement_rate': (both / len(comp)) * 100 if len(comp) > 0 else 0,
            'ea_mae': round(ea_mae, 2),
            'ea_mape': round(ea_mape, 2),
            'ea_rmse': round(ea_rmse, 2),
            'box_mae': round(box_mae, 2),
            'box_mape': round(box_mape, 2),
            'box_rmse': round(box_rmse, 2),
            'perfect_ea_matches': perfect_ea,
            'perfect_box_matches': perfect_box,
            'ea_accuracy_pct': (perfect_ea / both) * 100 if both > 0 else 0,
            'box_accuracy_pct': (perfect_box / both) * 100 if both > 0 else 0
        }
        
        return metrics
    
    def generate_comparison_report(self):
        """Generate comparison report"""
        metrics = self.calculate_comparison_metrics()
        
        if metrics is None:
            return "No comparison metrics available"
        
        report = []
        report.append("\n" + "="*80)
        report.append("ORDER COMPARISON REPORT - SEPTEMBER 2025")
        report.append("ML Recommendations vs Actual Orders")
        report.append("="*80)
        
        # Overall Stats
        report.append("\n" + "-"*80)
        report.append("OVERALL STATISTICS")
        report.append("-"*80)
        report.append(f"Total Specs: {metrics['total_specs_compared']}")
        report.append(f"  Both ML & Actual ordered: {metrics['both_ordered']}")
        report.append(f"  ML only (not ordered): {metrics['ml_only']}")
        report.append(f"  Actual only (ML missed): {metrics['actual_only']}")
        report.append(f"  Agreement Rate: {metrics['agreement_rate']:.1f}%")
        
        # EA Comparison
        report.append("\n" + "-"*80)
        report.append("QUANTITY (EA) COMPARISON")
        report.append("-"*80)
        report.append(f"MAE: {metrics['ea_mae']:.2f} EA")
        report.append(f"MAPE: {metrics['ea_mape']:.2f}%")
        report.append(f"RMSE: {metrics['ea_rmse']:.2f} EA")
        report.append(f"Perfect Matches: {metrics['perfect_ea_matches']}/{metrics['both_ordered']} ({metrics['ea_accuracy_pct']:.1f}%)")
        
        # Box Comparison
        report.append("\n" + "-"*80)
        report.append("BOX COMPARISON")
        report.append("-"*80)
        report.append(f"MAE: {metrics['box_mae']:.2f} boxes")
        report.append(f"MAPE: {metrics['box_mape']:.2f}%")
        report.append(f"RMSE: {metrics['box_rmse']:.2f} boxes")
        report.append(f"Perfect Matches: {metrics['perfect_box_matches']}/{metrics['both_ordered']} ({metrics['box_accuracy_pct']:.1f}%)")
        
        # Detailed comparison for both ordered
        both_ordered = self.comparison[self.comparison['match_status'] == 'Both ordered'].copy()
        
        if len(both_ordered) > 0:
            report.append("\n" + "-"*80)
            report.append("DETAILED COMPARISON (Both Ordered)")
            report.append("-"*80)
            
            # Sort by absolute box difference
            both_ordered['abs_box_diff'] = both_ordered['box_diff'].abs()
            both_ordered = both_ordered.sort_values('abs_box_diff')
            
            for _, row in both_ordered.head(20).iterrows():
                report.append(f"\n{row['spec']} ({row['maker']}):")
                report.append(f"  ML: {row['total_ea_ordered']:.0f} EA ({row['total_boxes_ordered']:.0f} boxes)")
                report.append(f"  Actual: {row['actual_order_ea']:.0f} EA ({row['actual_order_boxes']:.0f} boxes)")
                report.append(f"  Diff: {row['ea_diff']:.0f} EA ({row['box_diff']:.0f} boxes)")
        
        # ML only (recommended but not ordered)
        ml_only = self.comparison[self.comparison['match_status'] == 'ML only']
        if len(ml_only) > 0:
            report.append("\n" + "-"*80)
            report.append(f"ML RECOMMENDED BUT NOT ORDERED ({len(ml_only)} specs)")
            report.append("-"*80)
            for _, row in ml_only.head(10).iterrows():
                report.append(f"{row['spec']}: {row['total_ea_ordered']:.0f} EA ({row['total_boxes_ordered']:.0f} boxes)")
        
        # Actual only (ordered but ML didn't recommend)
        actual_only = self.comparison[self.comparison['match_status'] == 'Actual only']
        if len(actual_only) > 0:
            report.append("\n" + "-"*80)
            report.append(f"ORDERED BUT ML DIDN'T RECOMMEND ({len(actual_only)} specs)")
            report.append("-"*80)
            for _, row in actual_only.head(10).iterrows():
                report.append(f"{row['spec']}: {row['actual_order_ea']:.0f} EA ({row['actual_order_boxes']:.0f} boxes)")
        
        report.append("\n" + "="*80)
        
        return "\n".join(report)
    
    def export_comparison(self):
        """Export comparison results"""
        if self.comparison is None:
            print("No comparison data to export")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Export detailed comparison
        filename = f"test/order_comparison_september_{timestamp}.csv"
        self.comparison.to_csv(filename, index=False)
        print(f"\nComparison data exported to: {filename}")
        
        # Export report
        report_filename = f"test/order_comparison_report_{timestamp}.txt"
        with open(report_filename, 'w') as f:
            f.write(self.generate_comparison_report())
        print(f"Comparison report exported to: {report_filename}")
    
    def run_comparison(self):
        """Run complete comparison"""
        print("\n" + "="*80)
        print("ORDER COMPARISON - SEPTEMBER 2025")
        print("="*80)
        
        # 1. Prepare data
        self.prepare_data()
        
        # 2. Train models
        self.train_models()
        
        # 3. Generate ML recommendations
        self.generate_ml_recommendations()
        
        # 4. Extract actual orders
        self.extract_actual_orders()
        
        # 5. Compare
        self.compare_orders()
        
        # 6. Generate report
        report = self.generate_comparison_report()
        print(report)
        
        # 7. Export
        self.export_comparison()
        
        print("\n" + "="*80)
        print("COMPARISON COMPLETED!")
        print("="*80)


def main():
    """Main entry point"""
    data_path = "Bladder Machine Learning - Complete.csv"
    
    if not os.path.exists(data_path):
        print(f"Error: Data file not found: {data_path}")
        return
    
    # Run comparison
    comparison = OrderComparison(data_path)
    comparison.run_comparison()


if __name__ == "__main__":
    main()
