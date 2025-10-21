"""
Backtest Script - September 2025
Train model dengan data sampai Agustus 2025, predict September, compare dengan actual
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


class SeptemberBacktest:
    """Backtest untuk September 2025"""
    
    def __init__(self, data_path: str):
        self.data_path = data_path
        self.test_month = 9
        self.test_year = 2025
        
        # Data splits
        self.df_train = None  # Data sampai Agustus 2025
        self.df_test = None   # Data September 2025
        self.df_full = None   # Full data
        
        # Components
        self.preprocessor = None
        self.engineer = None
        self.predictor = None
        self.optimizer = None
        self.recommender = None
        
        # Results
        self.predictions = {}
        self.actuals = {}
        self.metrics = {}
    
    def load_and_split_data(self):
        """Load data dan split untuk training (sampai Aug) dan testing (Sept)"""
        print("\n" + "="*80)
        print("LOADING AND SPLITTING DATA")
        print("="*80)
        
        # Load full data
        self.preprocessor = DataPreprocessor(self.data_path)
        self.df_full = self.preprocessor.preprocess()
        
        # Split data: Training (sampai Agustus 2025), Testing (September 2025)
        self.df_train = self.df_full[
            ~((self.df_full['Month'] == self.test_month) & 
              (self.df_full['Year'] == self.test_year))
        ].copy()
        
        self.df_test = self.df_full[
            (self.df_full['Month'] == self.test_month) & 
            (self.df_full['Year'] == self.test_year)
        ].copy()
        
        print(f"\nTraining data: {len(self.df_train)} rows (Jan 2024 - Aug 2025)")
        print(f"Testing data: {len(self.df_test)} rows (Sep 2025)")
        print(f"Total specs in test: {len(self.df_test['Code'].unique())}")
    
    def prepare_features(self):
        """Prepare features untuk training data"""
        print("\n" + "="*80)
        print("FEATURE ENGINEERING")
        print("="*80)
        
        # Feature engineering pada training data
        self.engineer = FeatureEngineer(self.df_train)
        df_train_features = self.engineer.engineer_features()
        feature_cols = self.engineer.get_feature_columns()
        
        print(f"Features created: {len(feature_cols)} features")
        
        return df_train_features, feature_cols
    
    def train_models(self, df_train_features: pd.DataFrame, feature_cols: list):
        """Train models dengan data sampai Agustus"""
        print("\n" + "="*80)
        print("TRAINING MODELS (Data sampai Agustus 2025)")
        print("="*80)
        
        # Initialize predictor
        self.predictor = BladderPredictor(model_dir="test/models_backtest")
        
        # Get specs yang ada di test data
        test_specs = self.df_test['Code'].unique().tolist()
        
        # Train models untuk specs yang akan di-test
        results = self.predictor.train_all_specs(
            df_train_features,
            feature_cols,
            specs=test_specs,
            min_samples=6,  # Lower threshold untuk backtest
            engineer=self.engineer  # Pass engineer object
        )
        
        print(f"\nModels trained: {len(results)} specs")
        
        return results
    
    def predict_september(self, df_train_features: pd.DataFrame, feature_cols: list):
        """Predict untuk September 2025"""
        print("\n" + "="*80)
        print("PREDICTING SEPTEMBER 2025")
        print("="*80)
        
        predictions = {}
        
        for spec in self.predictor.models.keys():
            try:
                predicted_scrap = self.predictor.predict_next_month(
                    df_train_features,
                    feature_cols,
                    spec,
                    self.test_month,
                    self.test_year
                )
                predictions[spec] = predicted_scrap
                
            except Exception as e:
                print(f"Error predicting {spec}: {str(e)}")
                continue
        
        self.predictions = predictions
        print(f"\nPredictions made: {len(predictions)} specs")
        
        return predictions
    
    def get_actual_september(self):
        """Get actual scrap dari September 2025"""
        print("\n" + "="*80)
        print("EXTRACTING ACTUAL SEPTEMBER DATA")
        print("="*80)
        
        actuals = {}
        
        for _, row in self.df_test.iterrows():
            spec = row['Code']
            actual_scrap = row['Scrap']
            actuals[spec] = actual_scrap
        
        self.actuals = actuals
        print(f"\nActual data extracted: {len(actuals)} specs")
        
        return actuals
    
    def calculate_metrics(self):
        """Calculate accuracy metrics"""
        print("\n" + "="*80)
        print("CALCULATING METRICS")
        print("="*80)
        
        # Get common specs (yang ada di predictions dan actuals)
        common_specs = set(self.predictions.keys()) & set(self.actuals.keys())
        
        if len(common_specs) == 0:
            print("No common specs found!")
            return None
        
        results = []
        
        for spec in common_specs:
            pred = self.predictions[spec]
            actual = self.actuals[spec]
            
            # Skip if actual is 0 (avoid division by zero)
            if actual == 0:
                continue
            
            # Calculate errors
            error = pred - actual
            abs_error = abs(error)
            pct_error = (abs_error / actual) * 100 if actual > 0 else 0
            squared_error = error ** 2
            
            # Get spec info
            spec_data = self.df_test[self.df_test['Code'] == spec].iloc[0]
            maker = spec_data['Maker']
            capacity = spec_data[f'Capa_{maker}'] if pd.notna(maker) else 0
            
            # Calculate boxes
            actual_boxes = np.ceil(actual / capacity) if capacity > 0 else 0
            pred_boxes = np.ceil(pred / capacity) if capacity > 0 else 0
            box_error = abs(pred_boxes - actual_boxes)
            
            results.append({
                'spec': spec,
                'maker': maker,
                'actual_scrap': actual,
                'predicted_scrap': round(pred, 2),
                'error': round(error, 2),
                'abs_error': round(abs_error, 2),
                'pct_error': round(pct_error, 2),
                'squared_error': round(squared_error, 2),
                'capacity_per_box': capacity,
                'actual_boxes': int(actual_boxes),
                'predicted_boxes': int(pred_boxes),
                'box_error': int(box_error)
            })
        
        metrics_df = pd.DataFrame(results)
        
        # Overall metrics
        rmse = np.sqrt(metrics_df['squared_error'].mean())
        mae = metrics_df['abs_error'].mean()
        mape = metrics_df['pct_error'].mean()
        
        # R-squared
        ss_res = metrics_df['squared_error'].sum()
        ss_tot = ((metrics_df['actual_scrap'] - metrics_df['actual_scrap'].mean()) ** 2).sum()
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Box accuracy
        box_mae = metrics_df['box_error'].mean()
        perfect_box_predictions = len(metrics_df[metrics_df['box_error'] == 0])
        box_accuracy = (perfect_box_predictions / len(metrics_df)) * 100
        
        overall_metrics = {
            'total_specs': len(metrics_df),
            'rmse': round(rmse, 2),
            'mae': round(mae, 2),
            'mape': round(mape, 2),
            'r2': round(r2, 4),
            'box_mae': round(box_mae, 2),
            'box_accuracy_pct': round(box_accuracy, 2),
            'perfect_box_predictions': perfect_box_predictions
        }
        
        self.metrics = {
            'overall': overall_metrics,
            'by_spec': metrics_df
        }
        
        print(f"\nMetrics calculated for {len(metrics_df)} specs")
        
        return self.metrics
    
    def generate_report(self):
        """Generate comprehensive backtest report"""
        if not self.metrics:
            print("No metrics available. Run calculate_metrics first.")
            return
        
        report = []
        report.append("\n" + "="*80)
        report.append("SEPTEMBER 2025 BACKTEST REPORT")
        report.append("="*80)
        
        # Overall Performance
        overall = self.metrics['overall']
        report.append("\n" + "-"*80)
        report.append("OVERALL PERFORMANCE")
        report.append("-"*80)
        report.append(f"Total Specs Evaluated: {overall['total_specs']}")
        report.append(f"\nScrap Prediction Accuracy:")
        report.append(f"  RMSE: {overall['rmse']:.2f} EA")
        report.append(f"  MAE: {overall['mae']:.2f} EA")
        report.append(f"  MAPE: {overall['mape']:.2f}%")
        report.append(f"  R²: {overall['r2']:.4f}")
        report.append(f"\nBox Prediction Accuracy:")
        report.append(f"  Box MAE: {overall['box_mae']:.2f} boxes")
        report.append(f"  Perfect Predictions: {overall['perfect_box_predictions']}/{overall['total_specs']} ({overall['box_accuracy_pct']:.1f}%)")
        
        # By Maker
        by_spec_df = self.metrics['by_spec']
        report.append("\n" + "-"*80)
        report.append("PERFORMANCE BY MAKER")
        report.append("-"*80)
        
        for maker in by_spec_df['maker'].dropna().unique():
            maker_data = by_spec_df[by_spec_df['maker'] == maker]
            report.append(f"\n{maker}:")
            report.append(f"  Specs: {len(maker_data)}")
            report.append(f"  RMSE: {np.sqrt(maker_data['squared_error'].mean()):.2f} EA")
            report.append(f"  MAPE: {maker_data['pct_error'].mean():.2f}%")
            report.append(f"  Box MAE: {maker_data['box_error'].mean():.2f} boxes")
        
        # Top 10 Best Predictions
        report.append("\n" + "-"*80)
        report.append("TOP 10 BEST PREDICTIONS (by % Error)")
        report.append("-"*80)
        best = by_spec_df.nsmallest(10, 'pct_error')
        for _, row in best.iterrows():
            report.append(f"\n{row['spec']} ({row['maker']}):")
            report.append(f"  Actual: {row['actual_scrap']:.0f} EA ({row['actual_boxes']} boxes)")
            report.append(f"  Predicted: {row['predicted_scrap']:.0f} EA ({row['predicted_boxes']} boxes)")
            report.append(f"  Error: {row['pct_error']:.1f}%")
        
        # Top 10 Worst Predictions
        report.append("\n" + "-"*80)
        report.append("TOP 10 WORST PREDICTIONS (by % Error)")
        report.append("-"*80)
        worst = by_spec_df.nlargest(10, 'pct_error')
        for _, row in worst.iterrows():
            report.append(f"\n{row['spec']} ({row['maker']}):")
            report.append(f"  Actual: {row['actual_scrap']:.0f} EA ({row['actual_boxes']} boxes)")
            report.append(f"  Predicted: {row['predicted_scrap']:.0f} EA ({row['predicted_boxes']} boxes)")
            report.append(f"  Error: {row['pct_error']:.1f}%")
        
        # Error Distribution
        report.append("\n" + "-"*80)
        report.append("ERROR DISTRIBUTION")
        report.append("-"*80)
        report.append(f"Excellent (<10% error): {len(by_spec_df[by_spec_df['pct_error'] < 10])} specs")
        report.append(f"Good (10-20% error): {len(by_spec_df[(by_spec_df['pct_error'] >= 10) & (by_spec_df['pct_error'] < 20)])} specs")
        report.append(f"Fair (20-30% error): {len(by_spec_df[(by_spec_df['pct_error'] >= 20) & (by_spec_df['pct_error'] < 30)])} specs")
        report.append(f"Poor (>30% error): {len(by_spec_df[by_spec_df['pct_error'] >= 30])} specs")
        
        report.append("\n" + "="*80)
        
        return "\n".join(report)
    
    def export_results(self):
        """Export results to CSV"""
        if not self.metrics:
            print("No metrics to export")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Export detailed results
        filename = f"test/backtest_september_results_{timestamp}.csv"
        self.metrics['by_spec'].to_csv(filename, index=False)
        print(f"\nDetailed results exported to: {filename}")
        
        # Export summary
        summary_filename = f"test/backtest_september_summary_{timestamp}.txt"
        with open(summary_filename, 'w') as f:
            f.write(self.generate_report())
        print(f"Summary report exported to: {summary_filename}")
    
    def run_backtest(self):
        """Run complete backtest"""
        print("\n" + "="*80)
        print("SEPTEMBER 2025 BACKTEST")
        print("Train with data until August 2025, predict September 2025")
        print("="*80)
        
        # 1. Load and split data
        self.load_and_split_data()
        
        # 2. Prepare features
        df_train_features, feature_cols = self.prepare_features()
        
        # 3. Train models
        self.train_models(df_train_features, feature_cols)
        
        # 4. Predict September
        self.predict_september(df_train_features, feature_cols)
        
        # 5. Get actual September data
        self.get_actual_september()
        
        # 6. Calculate metrics
        self.calculate_metrics()
        
        # 7. Generate and display report
        report = self.generate_report()
        print(report)
        
        # 8. Export results
        self.export_results()
        
        print("\n" + "="*80)
        print("BACKTEST COMPLETED!")
        print("="*80)


def main():
    """Main entry point"""
    data_path = "Bladder Machine Learning - Complete.csv"
    
    if not os.path.exists(data_path):
        print(f"Error: Data file not found: {data_path}")
        return
    
    # Run backtest
    backtest = SeptemberBacktest(data_path)
    backtest.run_backtest()


if __name__ == "__main__":
    main()
