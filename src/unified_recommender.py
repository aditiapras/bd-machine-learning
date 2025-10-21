"""
Unified Order Recommender - 3 Modes
Supports: Hybrid, Hybrid+, and Pure ML modes
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from enum import Enum

from src.model_training import BladderPredictor
from src.constraint_optimizer import ConstraintOptimizer
from src.order_recommender import OrderRecommender
from src.ml_order_recommender import MLOrderRecommender


class RecommenderMode(Enum):
    """Recommendation modes"""
    HYBRID = "hybrid"           # ML scrap + Rule-based decision/quantity
    HYBRID_PLUS = "hybrid+"     # ML all + Business validation
    PURE_ML = "pure_ml"         # ML all, no rules


class UnifiedOrderRecommender:
    """
    Unified recommender supporting 3 modes:
    1. Hybrid: ML for scrap prediction, rules for order decision/quantity
    2. Hybrid+: ML for all, with business logic validation
    3. Pure ML: ML for all, no business rules
    """
    
    def __init__(self, mode: RecommenderMode = RecommenderMode.HYBRID):
        """
        Initialize unified recommender
        
        Args:
            mode: Recommendation mode (HYBRID, HYBRID_PLUS, or PURE_ML)
        """
        self.mode = mode
        self.scrap_predictor = None
        self.optimizer = None
        self.hybrid_recommender = None
        self.ml_recommender = None
        
        print(f"="*80)
        print(f"UNIFIED ORDER RECOMMENDER - MODE: {mode.value.upper()}")
        print(f"="*80)
    
    def set_mode(self, mode: RecommenderMode):
        """Change recommendation mode"""
        self.mode = mode
        print(f"\n✅ Mode changed to: {mode.value.upper()}")
    
    def train(self, df: pd.DataFrame, df_features: pd.DataFrame, 
             feature_cols: List[str], specs: List[str] = None):
        """
        Train models based on mode
        
        Args:
            df: Original dataframe
            df_features: Feature-engineered dataframe
            feature_cols: List of feature columns
            specs: List of specs to train (None = all)
        """
        print(f"\n{'='*80}")
        print(f"TRAINING MODELS - MODE: {self.mode.value.upper()}")
        print(f"{'='*80}")
        
        # Train scrap predictor (needed for all modes)
        print("\n1. Training scrap predictor...")
        self.scrap_predictor = BladderPredictor()
        from src.feature_engineering import FeatureEngineer
        engineer = FeatureEngineer(df)
        self.scrap_predictor.train_all_specs(df_features, feature_cols, specs, engineer=engineer)
        print(f"   ✅ Scrap predictor trained: {len(self.scrap_predictor.models)} models")
        
        if self.mode == RecommenderMode.HYBRID:
            # Hybrid: Only need scrap predictor + optimizer
            print("\n2. Initializing constraint optimizer...")
            self.optimizer = ConstraintOptimizer()
            self.hybrid_recommender = OrderRecommender(self.scrap_predictor, self.optimizer)
            print("   ✅ Hybrid mode ready")
            
        elif self.mode == RecommenderMode.PURE_ML:
            # Pure ML: Train ML order models
            print("\n2. Training ML order models...")
            self.ml_recommender = MLOrderRecommender(self.scrap_predictor)
            self.ml_recommender.train_all_models(df, df_features, feature_cols, specs)
            print("   ✅ Pure ML mode ready")
            
        elif self.mode == RecommenderMode.HYBRID_PLUS:
            # Hybrid+: Train both
            print("\n2. Training ML order models...")
            self.ml_recommender = MLOrderRecommender(self.scrap_predictor)
            self.ml_recommender.train_all_models(df, df_features, feature_cols, specs)
            
            print("\n3. Initializing constraint optimizer...")
            self.optimizer = ConstraintOptimizer()
            print("   ✅ Hybrid+ mode ready")
        
        print(f"\n{'='*80}")
        print(f"✅ TRAINING COMPLETED - MODE: {self.mode.value.upper()}")
        print(f"{'='*80}")
    
    def predict(self, df: pd.DataFrame, df_features: pd.DataFrame,
               feature_cols: List[str], specs: List[str] = None) -> Tuple[pd.DataFrame, Dict]:
        """
        Generate order recommendations based on mode
        
        Args:
            df: Original dataframe
            df_features: Feature-engineered dataframe
            feature_cols: List of feature columns
            specs: List of specs to predict (None = all)
            
        Returns:
            Tuple of (orders_df, summary)
        """
        print(f"\n{'='*80}")
        print(f"GENERATING PREDICTIONS - MODE: {self.mode.value.upper()}")
        print(f"{'='*80}")
        
        if self.mode == RecommenderMode.HYBRID:
            return self._predict_hybrid(df, df_features, feature_cols, specs)
        elif self.mode == RecommenderMode.PURE_ML:
            return self._predict_pure_ml(df, df_features, specs)
        elif self.mode == RecommenderMode.HYBRID_PLUS:
            return self._predict_hybrid_plus(df, df_features, feature_cols, specs)
    
    def _predict_hybrid(self, df: pd.DataFrame, df_features: pd.DataFrame,
                       feature_cols: List[str], specs: List[str]) -> Tuple[pd.DataFrame, Dict]:
        """Hybrid mode: ML scrap + Rule-based decision/quantity"""
        print("\n📊 Using HYBRID approach:")
        print("  • ML: Scrap prediction (XGBoost)")
        print("  • Rules: Order decision & quantity")
        print("  • Business logic: Lead time, safety stock, containers")
        
        orders_df, summary = self.hybrid_recommender.generate_order_recommendations(
            df, df_features, feature_cols, specs=specs, include_safety_stock=True
        )
        
        print(f"\n✅ Hybrid predictions: {len(orders_df)} specs")
        return orders_df, summary
    
    def _predict_pure_ml(self, df: pd.DataFrame, df_features: pd.DataFrame,
                        specs: List[str]) -> Tuple[pd.DataFrame, Dict]:
        """Pure ML mode: ML for everything, no business rules"""
        print("\n🤖 Using PURE ML approach:")
        print("  • ML: Scrap prediction (XGBoost)")
        print("  • ML: Order decision (XGBoost Classifier)")
        print("  • ML: Order quantity (Global XGBoost Regressor)")
        print("  • Business features: Learned from data")
        
        orders_df = self.ml_recommender.predict_orders(df, df_features, specs)
        
        # Create summary
        summary = {
            'total_specs': len(orders_df),
            'total_ea': int(orders_df['predicted_quantity'].sum()) if len(orders_df) > 0 else 0,
            'total_boxes': 0,  # Not calculated in pure ML
            'total_containers_20ft': 0,
            'total_containers_40ft': 0
        }
        
        print(f"\n✅ Pure ML predictions: {len(orders_df)} specs")
        return orders_df, summary
    
    def _predict_hybrid_plus(self, df: pd.DataFrame, df_features: pd.DataFrame,
                            feature_cols: List[str], specs: List[str]) -> Tuple[pd.DataFrame, Dict]:
        """Hybrid+ mode: ML predictions + Business validation"""
        print("\n🚀 Using HYBRID+ approach:")
        print("  • ML: Scrap, decision, quantity (XGBoost)")
        print("  • Validation: Business rules (safety, containers)")
        print("  • Best of both worlds!")
        
        # Step 1: Get ML predictions
        ml_orders = self.ml_recommender.predict_orders(df, df_features, specs)
        
        if len(ml_orders) == 0:
            return ml_orders, {'total_specs': 0, 'total_ea': 0, 'total_boxes': 0,
                              'total_containers_20ft': 0, 'total_containers_40ft': 0}
        
        # Step 2: Apply business logic validation
        validated_orders = []
        
        for _, row in ml_orders.iterrows():
            spec = row['spec']
            ml_quantity = row['predicted_quantity']
            ml_prob = row['order_probability']
            
            # Get spec data
            spec_df = df[df['Code'] == spec].tail(1)
            if len(spec_df) == 0:
                continue
            
            spec_info = spec_df.iloc[0]
            current_stock = spec_info['Stock']
            predicted_scrap = row['predicted_scrap']
            maker = spec_info.get('Maker', 'Unknown')
            
            # Business logic validation
            validated_qty = self._apply_business_logic(
                ml_quantity, ml_prob, current_stock, predicted_scrap, maker, spec
            )
            
            if validated_qty > 0:
                # Calculate boxes
                capacity_map = {'DA': 40, 'XS': 30, 'HN': 30}
                capacity = capacity_map.get(maker, 30)
                boxes = int(np.ceil(validated_qty / capacity))
                
                validated_orders.append({
                    'spec': spec,
                    'maker': maker,
                    'predicted_scrap': predicted_scrap,
                    'current_stock': current_stock,
                    'ml_quantity': ml_quantity,
                    'ml_probability': ml_prob,
                    'total_ea_ordered': validated_qty,
                    'total_boxes_ordered': boxes,
                    'capacity_per_box': capacity,
                    'validation': 'business_logic_applied'
                })
        
        orders_df = pd.DataFrame(validated_orders)
        
        # Create summary
        if len(orders_df) > 0:
            summary = self._calculate_summary(orders_df)
        else:
            summary = {'total_specs': 0, 'total_ea': 0, 'total_boxes': 0,
                      'total_containers_20ft': 0, 'total_containers_40ft': 0}
        
        print(f"\n✅ Hybrid+ predictions: {len(orders_df)} specs")
        return orders_df, summary
    
    def _apply_business_logic(self, ml_quantity: float, ml_prob: float,
                              current_stock: float, predicted_scrap: float,
                              maker: str, spec: str) -> float:
        """
        Apply business logic validation to ML predictions
        
        Returns:
            Validated order quantity
        """
        # Calculate business metrics
        lead_time_weeks = 5.5
        consumption_leadtime = predicted_scrap / 4 * lead_time_weeks
        stock_at_delivery = current_stock - consumption_leadtime
        coverage_at_delivery = stock_at_delivery / (predicted_scrap + 1)
        
        # Rule 1: Force order if stockout risk
        if stock_at_delivery < 0:
            # Critical: Must order to prevent stockout
            min_order = abs(stock_at_delivery) + predicted_scrap * 1.0
            validated_qty = max(ml_quantity, min_order)
            return validated_qty
        
        # Rule 2: Don't order if stock > 6 months
        if coverage_at_delivery > 6.0:
            return 0  # Override ML - too much stock
        
        # Rule 3: Adjust ML quantity with safety buffer
        if ml_quantity > 0:
            # Add 10% safety buffer
            adjusted_qty = ml_quantity * 1.1
            
            # Round to container capacity
            capacity_map = {'DA': 40, 'XS': 30, 'HN': 30}
            capacity = capacity_map.get(maker, 30)
            boxes = int(np.ceil(adjusted_qty / capacity))
            final_qty = boxes * capacity
            
            # Maximum check: Don't exceed 6 months stock
            max_qty = max(0, predicted_scrap * 6 - current_stock)
            final_qty = min(final_qty, max_qty)
            
            return final_qty
        
        # Rule 4: Low confidence but critical - order minimum
        if ml_prob >= 0.3 and coverage_at_delivery < 1.0:
            capacity_map = {'DA': 40, 'XS': 30, 'HN': 30}
            capacity = capacity_map.get(maker, 30)
            return capacity  # Order 1 box minimum
        
        return 0
    
    def _calculate_summary(self, orders_df: pd.DataFrame) -> Dict:
        """Calculate order summary"""
        total_ea = int(orders_df['total_ea_ordered'].sum())
        total_boxes = int(orders_df['total_boxes_ordered'].sum())
        
        # Calculate containers by maker
        containers_20ft = 0
        containers_40ft = 0
        
        for maker in ['DA', 'XS', 'HN']:
            maker_orders = orders_df[orders_df['maker'] == maker]
            if len(maker_orders) > 0:
                maker_boxes = maker_orders['total_boxes_ordered'].sum()
                if maker == 'DA':
                    containers_20ft += int(np.ceil(maker_boxes / 20))
                else:
                    containers_20ft += int(np.ceil(maker_boxes / 28))
        
        return {
            'total_specs': len(orders_df),
            'total_ea': total_ea,
            'total_boxes': total_boxes,
            'total_containers_20ft': containers_20ft,
            'total_containers_40ft': containers_40ft
        }
    
    def compare_modes(self, df: pd.DataFrame, df_features: pd.DataFrame,
                     feature_cols: List[str], specs: List[str] = None) -> pd.DataFrame:
        """
        Compare all 3 modes side by side
        
        Returns:
            DataFrame with comparison results
        """
        print(f"\n{'='*80}")
        print("COMPARING ALL 3 MODES")
        print(f"{'='*80}")
        
        results = []
        
        for mode in [RecommenderMode.HYBRID, RecommenderMode.PURE_ML, RecommenderMode.HYBRID_PLUS]:
            self.set_mode(mode)
            orders_df, summary = self.predict(df, df_features, feature_cols, specs)
            
            results.append({
                'mode': mode.value,
                'specs': summary['total_specs'],
                'total_ea': summary['total_ea'],
                'total_boxes': summary['total_boxes'],
                'containers_20ft': summary['total_containers_20ft']
            })
        
        comparison_df = pd.DataFrame(results)
        
        print(f"\n{'='*80}")
        print("COMPARISON RESULTS")
        print(f"{'='*80}")
        print(comparison_df.to_string(index=False))
        
        return comparison_df
