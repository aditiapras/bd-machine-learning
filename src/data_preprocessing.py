"""
Data Preprocessing Module
Handles loading and cleaning of bladder data
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Tuple


class DataPreprocessor:
    """Preprocessor untuk data bladder"""
    
    def __init__(self, data_path: str):
        self.data_path = data_path
        self.df = None
        
    def load_data(self) -> pd.DataFrame:
        """Load data dari CSV"""
        print(f"Loading data from {self.data_path}...")
        self.df = pd.read_csv(self.data_path)
        print(f"Data loaded: {len(self.df)} rows, {len(self.df.columns)} columns")
        return self.df
    
    def clean_data(self) -> pd.DataFrame:
        """Clean dan transform data"""
        print("Cleaning data...")
        
        # Replace '-' dengan NaN untuk Main Maker
        self.df['Main Maker'] = self.df['Main Maker'].replace('-', np.nan)
        
        # Convert boolean columns
        self.df['Is Onboarding'] = self.df['Is Onboarding'].map({'TRUE': True, 'FALSE': False})
        
        # Parse ETA dates
        self.df['ETA'] = pd.to_datetime(self.df['ETA'], errors='coerce')
        
        # Fill NaN values untuk numeric columns dengan 0
        numeric_cols = [
            'Scrap (EA Bladder)', 'Prod Qty (EA Tire)', 'Cycle (EA Bladder/Tire)',
            'Stock (EA Bladder)', 'History Order (EA Bladder) HN',
            'History Order (EA Bladder) DA', 'History Order (EA Bladder) XS',
            'Standard Capa per Box HN', 'Standard Capa per Box DA',
            'Standard Capa per Box XS'
        ]
        
        for col in numeric_cols:
            self.df[col] = pd.to_numeric(self.df[col], errors='coerce').fillna(0)
        
        # Rename columns untuk kemudahan
        self.df = self.df.rename(columns={
            'Scrap (EA Bladder)': 'Scrap',
            'Prod Qty (EA Tire)': 'Prod_Qty',
            'Cycle (EA Bladder/Tire)': 'Cycle',
            'Stock (EA Bladder)': 'Stock',
            'History Order (EA Bladder) HN': 'Order_HN',
            'History Order (EA Bladder) DA': 'Order_DA',
            'History Order (EA Bladder) XS': 'Order_XS',
            'Standard Capa per Box HN': 'Capa_HN',
            'Standard Capa per Box DA': 'Capa_DA',
            'Standard Capa per Box XS': 'Capa_XS',
            'Main Maker': 'Maker',
            'Is Onboarding': 'Onboarding'
        })
        
        print(f"Data cleaned: {len(self.df)} rows")
        return self.df
    
    def calculate_onboarding_stock(self) -> pd.DataFrame:
        """
        Calculate stock tambahan dari onboarding orders
        Jika Onboarding = TRUE, tambahkan ke stock
        """
        print("Calculating onboarding stock...")
        
        # Total order dari semua maker
        self.df['Total_Order'] = (
            self.df['Order_HN'] + 
            self.df['Order_DA'] + 
            self.df['Order_XS']
        )
        
        # Adjusted stock = Stock + Onboarding Order (jika TRUE)
        self.df['Adjusted_Stock'] = self.df.apply(
            lambda row: row['Stock'] + row['Total_Order'] if row['Onboarding'] else row['Stock'],
            axis=1
        )
        
        print("Onboarding stock calculated")
        return self.df
    
    def get_latest_data(self) -> Tuple[int, int]:
        """Get bulan dan tahun terakhir dari data"""
        latest_year = self.df['Year'].max()
        latest_month = self.df[self.df['Year'] == latest_year]['Month'].max()
        return latest_month, latest_year
    
    def filter_by_spec(self, spec: str) -> pd.DataFrame:
        """Filter data by spec bladder"""
        return self.df[self.df['Code'] == spec].copy()
    
    def get_all_specs(self) -> list:
        """Get list semua spec bladder yang ada"""
        return sorted(self.df['Code'].unique().tolist())
    
    def get_specs_by_maker(self, maker: str) -> list:
        """Get list spec bladder untuk maker tertentu"""
        return sorted(self.df[self.df['Maker'] == maker]['Code'].unique().tolist())
    
    def preprocess(self) -> pd.DataFrame:
        """Run full preprocessing pipeline"""
        self.load_data()
        self.clean_data()
        self.calculate_onboarding_stock()
        
        print("\n=== Data Summary ===")
        print(f"Total records: {len(self.df)}")
        print(f"Date range: {self.df['Month'].min()}/{self.df['Year'].min()} - {self.df['Month'].max()}/{self.df['Year'].max()}")
        print(f"Total specs: {len(self.df['Code'].unique())}")
        print(f"Makers: {self.df['Maker'].dropna().unique().tolist()}")
        
        return self.df


if __name__ == "__main__":
    # Test preprocessing
    preprocessor = DataPreprocessor("../Bladder Machine Learning - Complete.csv")
    df = preprocessor.preprocess()
    print("\nFirst 5 rows:")
    print(df.head())
