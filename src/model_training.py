"""
Model Training Module
Train XGBoost models untuk prediksi bladder per spec
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split, TimeSeriesSplit
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import joblib
import os
from typing import Dict, Tuple, List
import warnings
warnings.filterwarnings('ignore')


class BladderPredictor:
    """XGBoost model untuk prediksi kebutuhan bladder"""
    
    def __init__(self, model_dir: str = "models/trained_models"):
        self.model_dir = model_dir
        self.models = {}  # Dictionary untuk store model per spec
        self.feature_importance = {}
        self.metrics = {}
        
        # Create model directory jika belum ada
        os.makedirs(model_dir, exist_ok=True)
    
    def prepare_train_test(self, df: pd.DataFrame, feature_cols: List[str], 
                          target_col: str = 'Scrap', test_size: float = 0.2) -> Tuple:
        """
        Prepare training dan testing data
        Menggunakan time-based split untuk time series
        """
        # Sort by time
        df = df.sort_values(['Year', 'Month'])
        
        # Features dan target
        X = df[feature_cols].copy()
        y = df[target_col].copy()
        
        # Time-based split (last 20% untuk testing)
        split_idx = int(len(df) * (1 - test_size))
        
        X_train = X.iloc[:split_idx]
        X_test = X.iloc[split_idx:]
        y_train = y.iloc[:split_idx]
        y_test = y.iloc[split_idx:]
        
        return X_train, X_test, y_train, y_test
    
    def train_model(self, X_train: pd.DataFrame, y_train: pd.Series, 
                   spec: str, params: Dict = None) -> xgb.XGBRegressor:
        """
        Train XGBoost model untuk spec tertentu
        """
        print(f"\nTraining model for spec: {spec}")
        print(f"Training samples: {len(X_train)}")
        
        # Default parameters
        if params is None:
            params = {
                'objective': 'reg:squarederror',
                'max_depth': 6,
                'learning_rate': 0.1,
                'n_estimators': 100,
                'subsample': 0.8,
                'colsample_bytree': 0.8,
                'random_state': 42,
                'verbosity': 0
            }
        
        # Train model
        model = xgb.XGBRegressor(**params)
        model.fit(X_train, y_train)
        
        # Store model
        self.models[spec] = model
        
        # Feature importance
        importance = pd.DataFrame({
            'feature': X_train.columns,
            'importance': model.feature_importances_
        }).sort_values('importance', ascending=False)
        
        self.feature_importance[spec] = importance
        
        print(f"Model trained for {spec}")
        print(f"\nTop 5 important features:")
        print(importance.head())
        
        return model
    
    def evaluate_model(self, model: xgb.XGBRegressor, X_test: pd.DataFrame, 
                      y_test: pd.Series, spec: str) -> Dict:
        """
        Evaluate model performance
        """
        # Predictions
        y_pred = model.predict(X_test)
        
        # Ensure non-negative predictions
        y_pred = np.maximum(y_pred, 0)
        
        # Calculate metrics
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)
        
        # MAPE (Mean Absolute Percentage Error)
        mape = np.mean(np.abs((y_test - y_pred) / (y_test + 1))) * 100  # +1 to avoid division by zero
        
        metrics = {
            'spec': spec,
            'rmse': rmse,
            'mae': mae,
            'r2': r2,
            'mape': mape,
            'n_test': len(y_test)
        }
        
        self.metrics[spec] = metrics
        
        print(f"\n=== Model Performance for {spec} ===")
        print(f"RMSE: {rmse:.2f}")
        print(f"MAE: {mae:.2f}")
        print(f"R²: {r2:.4f}")
        print(f"MAPE: {mape:.2f}%")
        
        return metrics
    
    def predict_next_month(self, df: pd.DataFrame, feature_cols: List[str], 
                          spec: str, next_month: int, next_year: int) -> float:
        """
        Predict kebutuhan bladder untuk bulan berikutnya
        """
        if spec not in self.models:
            print(f"Warning: No model found for {spec}")
            return 0
        
        model = self.models[spec]
        
        # Get latest data untuk spec
        spec_df = df[df['Code'] == spec].sort_values(['Year', 'Month'])
        
        if len(spec_df) == 0:
            return 0
        
        # Create features untuk next month
        latest = spec_df.iloc[-1].copy()
        
        # Update time features
        latest['Month'] = next_month
        latest['Month_Sin'] = np.sin(2 * np.pi * next_month / 12)
        latest['Month_Cos'] = np.cos(2 * np.pi * next_month / 12)
        latest['Quarter'] = ((next_month - 1) // 3) + 1
        
        # Update lag features (shift dari data sebelumnya)
        if len(spec_df) >= 3:
            latest['Scrap_Lag_1'] = spec_df.iloc[-1]['Scrap']
            latest['Scrap_Lag_2'] = spec_df.iloc[-2]['Scrap']
            latest['Scrap_Lag_3'] = spec_df.iloc[-3]['Scrap']
            latest['Stock_Lag_1'] = spec_df.iloc[-1]['Adjusted_Stock']
            latest['Stock_Lag_2'] = spec_df.iloc[-2]['Adjusted_Stock']
            latest['Stock_Lag_3'] = spec_df.iloc[-3]['Adjusted_Stock']
        
        # Update rolling features
        if len(spec_df) >= 3:
            latest['Scrap_Rolling_Mean_3'] = spec_df.iloc[-3:]['Scrap'].mean()
            latest['Scrap_Rolling_Std_3'] = spec_df.iloc[-3:]['Scrap'].std()
        if len(spec_df) >= 6:
            latest['Scrap_Rolling_Mean_6'] = spec_df.iloc[-6:]['Scrap'].mean()
            latest['Scrap_Rolling_Std_6'] = spec_df.iloc[-6:]['Scrap'].std()
        
        # Prepare features
        X_pred = latest[feature_cols].values.reshape(1, -1)
        
        # Predict
        prediction = model.predict(X_pred)[0]
        
        # Ensure non-negative
        prediction = max(0, prediction)
        
        return prediction
    
    def save_model(self, spec: str, filename: str = None):
        """Save model untuk spec tertentu"""
        if spec not in self.models:
            print(f"No model found for {spec}")
            return
        
        if filename is None:
            filename = f"{self.model_dir}/model_{spec}.pkl"
        
        joblib.dump(self.models[spec], filename)
        print(f"Model saved: {filename}")
    
    def load_model(self, spec: str, filename: str = None):
        """Load model untuk spec tertentu"""
        if filename is None:
            filename = f"{self.model_dir}/model_{spec}.pkl"
        
        if not os.path.exists(filename):
            print(f"Model file not found: {filename}")
            return None
        
        self.models[spec] = joblib.load(filename)
        print(f"Model loaded: {filename}")
        return self.models[spec]
    
    def save_all_models(self):
        """Save semua models"""
        for spec in self.models.keys():
            self.save_model(spec)
        
        # Save metrics
        metrics_df = pd.DataFrame(self.metrics.values())
        metrics_df.to_csv(f"{self.model_dir}/model_metrics.csv", index=False)
        print(f"\nAll models saved to {self.model_dir}")
    
    def load_all_models(self, specs: List[str]):
        """Load semua models untuk list of specs"""
        for spec in specs:
            self.load_model(spec)
    
    def get_performance_summary(self) -> pd.DataFrame:
        """Get summary of model performance"""
        if not self.metrics:
            print("No metrics available")
            return None
        
        df = pd.DataFrame(self.metrics.values())
        df = df.sort_values('rmse')
        
        return df
    
    def train_all_specs(self, df_features: pd.DataFrame, feature_cols: List[str], 
                       specs: List[str] = None, min_samples: int = 10) -> Dict:
        """
        Train models untuk semua specs atau list specs tertentu
        """
        if specs is None:
            specs = df_features['Code'].unique().tolist()
        
        print(f"\n{'='*60}")
        print(f"Training models for {len(specs)} specs")
        print(f"{'='*60}")
        
        results = {}
        
        for spec in specs:
            spec_df = df_features[df_features['Code'] == spec].copy()
            
            # Skip jika data terlalu sedikit
            if len(spec_df) < min_samples:
                print(f"\nSkipping {spec}: insufficient data ({len(spec_df)} samples)")
                continue
            
            try:
                # Prepare data
                X_train, X_test, y_train, y_test = self.prepare_train_test(
                    spec_df, feature_cols
                )
                
                # Train model
                model = self.train_model(X_train, y_train, spec)
                
                # Evaluate
                metrics = self.evaluate_model(model, X_test, y_test, spec)
                
                results[spec] = metrics
                
            except Exception as e:
                print(f"\nError training model for {spec}: {str(e)}")
                continue
        
        print(f"\n{'='*60}")
        print(f"Training completed: {len(results)}/{len(specs)} models trained")
        print(f"{'='*60}")
        
        return results


if __name__ == "__main__":
    # Test model training
    from data_preprocessing import DataPreprocessor
    from feature_engineering import FeatureEngineer
    
    # Load and preprocess data
    preprocessor = DataPreprocessor("../Bladder Machine Learning - Complete.csv")
    df = preprocessor.preprocess()
    
    # Feature engineering
    engineer = FeatureEngineer(df)
    df_features = engineer.engineer_features()
    
    # Get feature columns
    feature_cols = engineer.get_feature_columns()
    
    # Train model untuk satu spec sebagai test
    predictor = BladderPredictor()
    
    # Test dengan BE46AI
    spec_df = engineer.prepare_features_for_spec('BE46AI')
    if spec_df is not None and len(spec_df) >= 10:
        X_train, X_test, y_train, y_test = predictor.prepare_train_test(
            spec_df, feature_cols
        )
        model = predictor.train_model(X_train, y_train, 'BE46AI')
        metrics = predictor.evaluate_model(model, X_test, y_test, 'BE46AI')
