"""
Feature Engineering Module
Creates features untuk model machine learning
"""

import pandas as pd
import numpy as np
from typing import List


class FeatureEngineer:
    """Feature engineering untuk prediksi bladder"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        
    def create_time_features(self) -> pd.DataFrame:
        """Create time-based features"""
        print("Creating time features...")
        
        # Month as categorical (untuk seasonality)
        self.df['Month_Sin'] = np.sin(2 * np.pi * self.df['Month'] / 12)
        self.df['Month_Cos'] = np.cos(2 * np.pi * self.df['Month'] / 12)
        
        # Quarter
        self.df['Quarter'] = ((self.df['Month'] - 1) // 3) + 1
        
        return self.df
    
    def create_lag_features(self, spec: str, target_col: str = 'Scrap', lags: List[int] = [1, 2, 3]) -> pd.DataFrame:
        """
        Create lag features untuk spec tertentu
        Lag features = nilai bulan sebelumnya
        """
        spec_df = self.df[self.df['Code'] == spec].copy()
        spec_df = spec_df.sort_values(['Year', 'Month'])
        
        for lag in lags:
            spec_df[f'{target_col}_Lag_{lag}'] = spec_df[target_col].shift(lag)
        
        return spec_df
    
    def create_rolling_features(self, spec: str, target_col: str = 'Scrap', windows: List[int] = [3, 6]) -> pd.DataFrame:
        """
        Create rolling statistics features
        Rolling mean/std untuk capture trend
        """
        spec_df = self.df[self.df['Code'] == spec].copy()
        spec_df = spec_df.sort_values(['Year', 'Month'])
        
        for window in windows:
            spec_df[f'{target_col}_Rolling_Mean_{window}'] = (
                spec_df[target_col].rolling(window=window, min_periods=1).mean()
            )
            spec_df[f'{target_col}_Rolling_Std_{window}'] = (
                spec_df[target_col].rolling(window=window, min_periods=1).std().fillna(0)
            )
        
        return spec_df
    
    def create_ratio_features(self) -> pd.DataFrame:
        """Create ratio-based features"""
        print("Creating ratio features...")
        
        # Scrap rate (scrap per production)
        self.df['Scrap_Rate'] = np.where(
            self.df['Prod_Qty'] > 0,
            self.df['Scrap'] / self.df['Prod_Qty'],
            0
        )
        
        # Stock coverage (berapa bulan stock bisa cover scrap)
        self.df['Stock_Coverage'] = np.where(
            self.df['Scrap'] > 0,
            self.df['Adjusted_Stock'] / self.df['Scrap'],
            0
        )
        
        # Order ratio
        self.df['Order_Ratio'] = np.where(
            self.df['Scrap'] > 0,
            self.df['Total_Order'] / self.df['Scrap'],
            0
        )
        
        return self.df
    
    def create_maker_features(self) -> pd.DataFrame:
        """Create maker-based features"""
        print("Creating maker features...")
        
        # One-hot encoding untuk maker
        maker_dummies = pd.get_dummies(self.df['Maker'], prefix='Maker', dummy_na=True)
        self.df = pd.concat([self.df, maker_dummies], axis=1)
        
        # Capacity features
        self.df['Total_Capacity'] = (
            self.df['Capa_HN'] + 
            self.df['Capa_DA'] + 
            self.df['Capa_XS']
        )
        
        # Main capacity (capacity dari main maker)
        self.df['Main_Capacity'] = self.df.apply(
            lambda row: row[f'Capa_{row["Maker"]}'] if pd.notna(row['Maker']) else 0,
            axis=1
        )
        
        return self.df
    
    def create_trend_features(self, spec: str) -> pd.DataFrame:
        """Create trend features untuk spec tertentu"""
        spec_df = self.df[self.df['Code'] == spec].copy()
        spec_df = spec_df.sort_values(['Year', 'Month'])
        
        # Growth rate
        spec_df['Scrap_Growth'] = spec_df['Scrap'].pct_change().fillna(0)
        spec_df['Prod_Growth'] = spec_df['Prod_Qty'].pct_change().fillna(0)
        
        # Cumulative sum
        spec_df['Cumulative_Scrap'] = spec_df['Scrap'].cumsum()
        
        return spec_df
    
    def prepare_features_for_spec(self, spec: str) -> pd.DataFrame:
        """
        Prepare semua features untuk spec tertentu
        Ini akan digunakan untuk training model per spec
        """
        print(f"\nPreparing features for spec: {spec}")
        
        # Filter by spec
        spec_df = self.df[self.df['Code'] == spec].copy()
        
        if len(spec_df) == 0:
            print(f"Warning: No data for spec {spec}")
            return None
        
        # Sort by time
        spec_df = spec_df.sort_values(['Year', 'Month'])
        
        # Create lag features
        for lag in [1, 2, 3]:
            spec_df[f'Scrap_Lag_{lag}'] = spec_df['Scrap'].shift(lag)
            spec_df[f'Stock_Lag_{lag}'] = spec_df['Adjusted_Stock'].shift(lag)
        
        # Create rolling features
        for window in [3, 6]:
            spec_df[f'Scrap_Rolling_Mean_{window}'] = (
                spec_df['Scrap'].rolling(window=window, min_periods=1).mean()
            )
            spec_df[f'Scrap_Rolling_Std_{window}'] = (
                spec_df['Scrap'].rolling(window=window, min_periods=1).std().fillna(0)
            )
        
        # Create trend features
        spec_df['Scrap_Growth'] = spec_df['Scrap'].pct_change().fillna(0)
        spec_df['Prod_Growth'] = spec_df['Prod_Qty'].pct_change().fillna(0)
        
        # Drop rows dengan NaN di lag features (first few rows)
        # Tapi simpan minimal data untuk training
        spec_df = spec_df.fillna(0)
        
        # Handle infinite values
        spec_df = spec_df.replace([np.inf, -np.inf], 0)
        
        print(f"Features prepared: {len(spec_df)} rows, {len(spec_df.columns)} columns")
        
        return spec_df
    
    def get_feature_columns(self) -> List[str]:
        """Get list of feature columns untuk model"""
        feature_cols = [
            'Month', 'Month_Sin', 'Month_Cos', 'Quarter',
            'Prod_Qty', 'Cycle', 'Adjusted_Stock',
            'Scrap_Rate', 'Stock_Coverage', 'Order_Ratio',
            'Total_Capacity', 'Main_Capacity',
            'Scrap_Lag_1', 'Scrap_Lag_2', 'Scrap_Lag_3',
            'Stock_Lag_1', 'Stock_Lag_2', 'Stock_Lag_3',
            'Scrap_Rolling_Mean_3', 'Scrap_Rolling_Std_3',
            'Scrap_Rolling_Mean_6', 'Scrap_Rolling_Std_6',
            'Scrap_Growth', 'Prod_Growth'
        ]
        
        # Add maker dummies - these should exist after create_maker_features()
        maker_cols = [col for col in self.df.columns if col.startswith('Maker_')]
        feature_cols.extend(maker_cols)
        
        return feature_cols
    
    def engineer_features(self) -> pd.DataFrame:
        """Run full feature engineering pipeline"""
        print("\n=== Feature Engineering ===")
        self.create_time_features()
        self.create_ratio_features()
        self.create_maker_features()
        
        print(f"Total features created: {len(self.df.columns)}")
        return self.df


if __name__ == "__main__":
    # Test feature engineering
    from data_preprocessing import DataPreprocessor
    
    preprocessor = DataPreprocessor("../Bladder Machine Learning - Complete.csv")
    df = preprocessor.preprocess()
    
    engineer = FeatureEngineer(df)
    df_features = engineer.engineer_features()
    
    # Test untuk satu spec
    spec_df = engineer.prepare_features_for_spec('BE46AI')
    if spec_df is not None:
        print("\nFeatures for BE46AI:")
        print(spec_df.head())
