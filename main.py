"""
Bladder Machine Learning - Main CLI Application
"""

import os
import sys
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.data_preprocessing import DataPreprocessor
from src.feature_engineering import FeatureEngineer
from src.model_training import BladderPredictor
from src.constraint_optimizer import ConstraintOptimizer
from src.order_recommender import OrderRecommender


class BladderMLApp:
    """Main application class"""
    
    def __init__(self):
        self.data_path = "Bladder Machine Learning - Complete.csv"
        self.model_dir = "models/trained_models"
        
        # Initialize components
        self.preprocessor = None
        self.engineer = None
        self.predictor = None
        self.optimizer = None
        self.recommender = None
        
        # Data
        self.df = None
        self.df_features = None
        self.feature_cols = None
        
        # Check if models exist
        self.models_exist = os.path.exists(self.model_dir) and len(os.listdir(self.model_dir)) > 0
    
    def load_data(self):
        """Load and preprocess data"""
        print("\n" + "="*60)
        print("LOADING DATA")
        print("="*60)
        
        self.preprocessor = DataPreprocessor(self.data_path)
        self.df = self.preprocessor.preprocess()
        
        # Feature engineering
        self.engineer = FeatureEngineer(self.df)
        self.df_features = self.engineer.engineer_features()
        self.feature_cols = self.engineer.get_feature_columns()
        
        print("\nData loaded successfully!")
    
    def initialize_models(self):
        """Initialize model components"""
        self.predictor = BladderPredictor(self.model_dir)
        self.optimizer = ConstraintOptimizer()
        self.recommender = OrderRecommender(self.predictor, self.optimizer)
    
    def train_models(self, specs: list = None):
        """Train models untuk semua atau specific specs"""
        if self.df_features is None:
            self.load_data()
        
        if self.predictor is None:
            self.initialize_models()
        
        print("\n" + "="*60)
        print("TRAINING MODELS")
        print("="*60)
        
        # Get specs to train
        if specs is None:
            all_specs = self.preprocessor.get_all_specs()
            print(f"\nFound {len(all_specs)} specs in data")
            
            # Filter specs dengan data cukup
            specs_to_train = []
            for spec in all_specs:
                spec_df = self.engineer.prepare_features_for_spec(spec)
                if spec_df is not None and len(spec_df) >= 10:
                    specs_to_train.append(spec)
            
            print(f"Training models for {len(specs_to_train)} specs (with sufficient data)")
            specs = specs_to_train
        
        # Train models
        results = self.predictor.train_all_specs(
            self.df_features, 
            self.feature_cols, 
            specs,
            min_samples=10,
            engineer=self.engineer
        )
        
        # Save models
        if len(results) > 0:
            self.predictor.save_all_models()
            print("\n✓ Models trained and saved successfully!")
        else:
            print("\n✗ No models were trained")
        
        return results
    
    def load_models(self):
        """Load existing models"""
        if not self.models_exist:
            print("\n✗ No trained models found. Please train models first.")
            return False
        
        print("\nLoading trained models...")
        
        if self.predictor is None:
            self.initialize_models()
        
        # Get list of specs dengan trained models
        model_files = [f for f in os.listdir(self.model_dir) if f.startswith('model_') and f.endswith('.pkl')]
        specs = [f.replace('model_', '').replace('.pkl', '') for f in model_files]
        
        self.predictor.load_all_models(specs)
        
        print(f"✓ Loaded {len(specs)} trained models")
        return True
    
    def create_order(self):
        """Generate order recommendations"""
        print("\n" + "="*60)
        print("CREATE ORDER RECOMMENDATION")
        print("="*60)
        
        # Load data if not loaded
        if self.df is None:
            self.load_data()
        
        # Initialize models if not initialized
        if self.predictor is None:
            self.initialize_models()
        
        # Load or train models
        if not self.models_exist:
            print("\nNo trained models found. Training models first...")
            self.train_models()
        else:
            self.load_models()
        
        # Check if models loaded
        if len(self.predictor.models) == 0:
            print("\n✗ No models available. Cannot generate recommendations.")
            return
        
        # Generate recommendations
        print("\nGenerating order recommendations...")
        
        orders_df, summary = self.recommender.generate_order_recommendations(
            self.df,
            self.df_features,
            self.feature_cols,
            include_safety_stock=True
        )
        
        # Display report
        report = self.recommender.format_order_report(orders_df, summary)
        print(report)
        
        # Ask to export
        if len(orders_df) > 0:
            export = input("\nExport to CSV? (y/n): ").strip().lower()
            if export == 'y':
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"order_recommendations_{timestamp}.csv"
                self.recommender.export_order_to_csv(orders_df, filename)
    
    def show_model_performance(self):
        """Show model performance metrics"""
        print("\n" + "="*60)
        print("MODEL PERFORMANCE")
        print("="*60)
        
        # Load models if not loaded
        if self.predictor is None or len(self.predictor.models) == 0:
            if not self.load_models():
                return
        
        # Check if metrics exist
        metrics_file = f"{self.model_dir}/model_metrics.csv"
        if not os.path.exists(metrics_file):
            print("\n✗ No metrics found. Please retrain models.")
            return
        
        # Load and display metrics
        import pandas as pd
        metrics_df = pd.read_csv(metrics_file)
        
        print("\n" + "-"*60)
        print("OVERALL PERFORMANCE")
        print("-"*60)
        print(f"Total Models: {len(metrics_df)}")
        print(f"Average RMSE: {metrics_df['rmse'].mean():.2f}")
        print(f"Average MAE: {metrics_df['mae'].mean():.2f}")
        print(f"Average R²: {metrics_df['r2'].mean():.4f}")
        print(f"Average MAPE: {metrics_df['mape'].mean():.2f}%")
        
        # Top 10 best models
        print("\n" + "-"*60)
        print("TOP 10 BEST MODELS (by R²)")
        print("-"*60)
        top_models = metrics_df.nlargest(10, 'r2')
        print(top_models[['spec', 'rmse', 'mae', 'r2', 'mape']].to_string(index=False))
        
        # Bottom 10 worst models
        print("\n" + "-"*60)
        print("TOP 10 MODELS NEEDING IMPROVEMENT (by R²)")
        print("-"*60)
        bottom_models = metrics_df.nsmallest(10, 'r2')
        print(bottom_models[['spec', 'rmse', 'mae', 'r2', 'mape']].to_string(index=False))
        
        # Distribution
        print("\n" + "-"*60)
        print("PERFORMANCE DISTRIBUTION")
        print("-"*60)
        print(f"Excellent (R² > 0.8): {len(metrics_df[metrics_df['r2'] > 0.8])} models")
        print(f"Good (0.6 < R² ≤ 0.8): {len(metrics_df[(metrics_df['r2'] > 0.6) & (metrics_df['r2'] <= 0.8)])} models")
        print(f"Fair (0.4 < R² ≤ 0.6): {len(metrics_df[(metrics_df['r2'] > 0.4) & (metrics_df['r2'] <= 0.6)])} models")
        print(f"Poor (R² ≤ 0.4): {len(metrics_df[metrics_df['r2'] <= 0.4])} models")
    
    def retrain_models(self):
        """Retrain all models"""
        print("\n" + "="*60)
        print("RETRAIN MODELS")
        print("="*60)
        
        confirm = input("\nThis will retrain all models. Continue? (y/n): ").strip().lower()
        if confirm != 'y':
            print("Cancelled.")
            return
        
        # Load data if not loaded
        if self.df is None:
            self.load_data()
        
        # Train models
        self.train_models()
    
    def show_menu(self):
        """Display main menu"""
        print("\n" + "="*60)
        print("BLADDER MACHINE LEARNING - ORDER RECOMMENDATION SYSTEM")
        print("="*60)
        print("\n1. Create Order")
        print("2. Model Performance")
        print("3. Retrain Model")
        print("4. Exit")
        print("\n" + "-"*60)
    
    def run(self):
        """Run main application loop"""
        print("\n" + "="*60)
        print("Welcome to Bladder ML Order Recommendation System")
        print("="*60)
        
        # Check if data file exists
        if not os.path.exists(self.data_path):
            print(f"\n✗ Error: Data file not found: {self.data_path}")
            print("Please ensure the CSV file is in the same directory as main.py")
            return
        
        while True:
            self.show_menu()
            
            choice = input("Select option (1-4): ").strip()
            
            if choice == '1':
                self.create_order()
            elif choice == '2':
                self.show_model_performance()
            elif choice == '3':
                self.retrain_models()
            elif choice == '4':
                print("\nThank you for using Bladder ML System. Goodbye!")
                break
            else:
                print("\n✗ Invalid option. Please select 1-4.")
            
            input("\nPress Enter to continue...")


def main():
    """Main entry point"""
    app = BladderMLApp()
    app.run()


if __name__ == "__main__":
    main()
