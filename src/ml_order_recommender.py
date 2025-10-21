"""
Pure ML Order Recommender
Uses ML for both scrap prediction AND order decision/quantity
No rule-based logic - fully data-driven
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from typing import Dict, List, Tuple
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score


class MLOrderRecommender:
    """
    Pure ML approach for order recommendations
    
    Components:
    1. Scrap Predictor (XGBoost Regressor) - predict monthly scrap
    2. Order Classifier (XGBoost Classifier) - predict if should order
    3. Quantity Regressor (XGBoost Regressor) - predict order quantity
    """
    
    def __init__(self, scrap_predictor=None):
        """
        Initialize ML Order Recommender
        
        Args:
            scrap_predictor: Pre-trained scrap prediction model
        """
        self.scrap_predictor = scrap_predictor
        self.order_classifiers = {}  # Spec -> classifier model
        self.quantity_regressors = {}  # Spec -> quantity model
        self.global_quantity_model = None  # Global model for all specs
        self.feature_cols = []
        self.spec_encoder = None  # For encoding spec names
        
    def prepare_training_data(self, df: pd.DataFrame, df_features: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare training data with order labels from history
        
        Args:
            df: Original dataframe with order history
            df_features: Feature-engineered dataframe
            
        Returns:
            DataFrame with features and labels (did_order, order_quantity)
        """
        print("\n" + "="*80)
        print("PREPARING TRAINING DATA FOR ML ORDER MODELS")
        print("="*80)
        
        # Merge features with original data to get order history
        training_data = df_features.copy()
        
        # Reset indices to ensure alignment
        df_reset = df.reset_index(drop=True)
        training_data = training_data.reset_index(drop=True)
        
        # Get order columns from preprocessed df (column names after preprocessing)
        order_hn = df_reset['Order_HN'].fillna(0) if 'Order_HN' in df_reset.columns else 0
        order_da = df_reset['Order_DA'].fillna(0) if 'Order_DA' in df_reset.columns else 0
        order_xs = df_reset['Order_XS'].fillna(0) if 'Order_XS' in df_reset.columns else 0
        
        # Calculate total order per row
        training_data['total_order'] = order_hn + order_da + order_xs
        
        # Create labels
        training_data['did_order'] = (training_data['total_order'] > 0).astype(int)
        training_data['order_quantity'] = training_data['total_order']
        
        # Add lead time features
        training_data['consumption_leadtime'] = training_data['Scrap'] / 4 * 5.5
        training_data['stock_at_delivery'] = training_data['Stock'] - training_data['consumption_leadtime']
        training_data['coverage_at_delivery'] = training_data['stock_at_delivery'] / (training_data['Scrap'] + 1)
        
        # Add business logic features
        training_data['stockout_risk'] = (training_data['stock_at_delivery'] < 0).astype(int)
        training_data['low_coverage'] = (training_data['coverage_at_delivery'] < 1.0).astype(int)
        training_data['urgency_score'] = (
            (training_data['Scrap'] / (training_data['Stock'] + 1)) * 100
        ).clip(0, 100)
        
        print(f"Training data prepared: {len(training_data)} rows")
        print(f"  Orders: {training_data['did_order'].sum()} ({training_data['did_order'].mean()*100:.1f}%)")
        print(f"  Avg order quantity: {training_data[training_data['did_order']==1]['order_quantity'].mean():.1f} EA")
        
        return training_data
    
    def train_order_classifier(self, training_data: pd.DataFrame, feature_cols: List[str], 
                               spec: str) -> Tuple[xgb.XGBClassifier, Dict]:
        """
        Train classifier to predict if should order
        
        Args:
            training_data: Training data with labels
            feature_cols: List of feature column names
            spec: Spec code
            
        Returns:
            Trained classifier model and metrics
        """
        spec_data = training_data[training_data['Code'] == spec].copy()
        
        if len(spec_data) < 10:
            return None, {'error': 'Insufficient data'}
        
        # Add business features to feature list
        business_features = ['consumption_leadtime', 'stock_at_delivery', 'coverage_at_delivery',
                            'stockout_risk', 'low_coverage', 'urgency_score']
        extended_features = feature_cols + [f for f in business_features if f in spec_data.columns]
        
        # Prepare features and labels
        X = spec_data[extended_features]
        y = spec_data['did_order']
        
        # Handle class imbalance - boost positive class more
        if (y == 1).sum() > 0:
            scale_pos_weight = ((y == 0).sum() / (y == 1).sum()) * 1.5  # Boost by 1.5x
        else:
            scale_pos_weight = 1
        
        # Train model
        model = xgb.XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            scale_pos_weight=scale_pos_weight,
            random_state=42,
            eval_metric='logloss'
        )
        
        # Split for validation
        if len(X) >= 20:
            # Only stratify if both classes have at least 2 samples
            can_stratify = y.nunique() > 1 and y.value_counts().min() >= 2
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y if can_stratify else None
            )
            model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
            
            # Calculate metrics
            y_pred = model.predict(X_val)
            metrics = {
                'accuracy': accuracy_score(y_val, y_pred),
                'precision': precision_score(y_val, y_pred, zero_division=0),
                'recall': recall_score(y_val, y_pred, zero_division=0),
                'f1': f1_score(y_val, y_pred, zero_division=0)
            }
        else:
            model.fit(X, y)
            y_pred = model.predict(X)
            metrics = {
                'accuracy': accuracy_score(y, y_pred),
                'precision': precision_score(y, y_pred, zero_division=0),
                'recall': recall_score(y, y_pred, zero_division=0),
                'f1': f1_score(y, y_pred, zero_division=0)
            }
        
        return model, metrics
    
    def train_quantity_regressor(self, training_data: pd.DataFrame, feature_cols: List[str],
                                spec: str) -> Tuple[xgb.XGBRegressor, Dict]:
        """
        Train regressor to predict order quantity
        
        Args:
            training_data: Training data with labels
            feature_cols: List of feature column names
            spec: Spec code
            
        Returns:
            Trained regressor model and metrics
        """
        spec_data = training_data[training_data['Code'] == spec].copy()
        
        # Only use rows where order was made
        spec_data = spec_data[spec_data['did_order'] == 1]
        
        if len(spec_data) < 5:
            return None, {'error': 'Insufficient order data'}
        
        # Prepare features and labels
        X = spec_data[feature_cols]
        y = spec_data['order_quantity']
        
        # Train model
        model = xgb.XGBRegressor(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            random_state=42
        )
        
        # Split for validation if enough data
        if len(X) >= 10:
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
            
            # Calculate metrics
            y_pred = model.predict(X_val)
            mae = np.mean(np.abs(y_val - y_pred))
            rmse = np.sqrt(np.mean((y_val - y_pred)**2))
            mape = np.mean(np.abs((y_val - y_pred) / (y_val + 1))) * 100
            
            metrics = {'mae': mae, 'rmse': rmse, 'mape': mape}
        else:
            model.fit(X, y)
            y_pred = model.predict(X)
            mae = np.mean(np.abs(y - y_pred))
            rmse = np.sqrt(np.mean((y - y_pred)**2))
            mape = np.mean(np.abs((y - y_pred) / (y + 1))) * 100
            
            metrics = {'mae': mae, 'rmse': rmse, 'mape': mape}
        
        return model, metrics
    
    def train_global_quantity_model(self, training_data: pd.DataFrame, feature_cols: List[str]) -> Tuple[xgb.XGBRegressor, Dict]:
        """
        Train a single global regressor for all specs
        Uses spec as a feature to learn patterns across all orders
        
        Args:
            training_data: Training data with labels
            feature_cols: List of feature column names
            
        Returns:
            Trained global regressor and metrics
        """
        from sklearn.preprocessing import LabelEncoder
        
        # Only use rows where order was made
        order_data = training_data[training_data['did_order'] == 1].copy()
        
        if len(order_data) < 10:
            return None, {'error': 'Insufficient order data'}
        
        print(f"\nTraining global quantity model with {len(order_data)} orders...")
        
        # Encode spec names as categorical feature
        self.spec_encoder = LabelEncoder()
        order_data['spec_encoded'] = self.spec_encoder.fit_transform(order_data['Code'])
        
        # Prepare features (add spec as feature)
        feature_cols_with_spec = feature_cols + ['spec_encoded']
        X = order_data[feature_cols_with_spec]
        y = order_data['order_quantity']
        
        # Train model
        model = xgb.XGBRegressor(
            n_estimators=150,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            min_child_weight=3
        )
        
        # Split for validation
        if len(X) >= 50:
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
            
            # Calculate metrics
            y_pred = model.predict(X_val)
            mae = np.mean(np.abs(y_val - y_pred))
            rmse = np.sqrt(np.mean((y_val - y_pred)**2))
            mape = np.mean(np.abs((y_val - y_pred) / (y_val + 1))) * 100
            r2 = 1 - (np.sum((y_val - y_pred)**2) / np.sum((y_val - y_val.mean())**2))
            
            metrics = {'mae': mae, 'rmse': rmse, 'mape': mape, 'r2': r2, 'samples': len(order_data)}
            
            print(f"  Global model performance:")
            print(f"    MAE: {mae:.1f} EA")
            print(f"    RMSE: {rmse:.1f} EA")
            print(f"    MAPE: {mape:.1f}%")
            print(f"    R²: {r2:.3f}")
        else:
            model.fit(X, y)
            y_pred = model.predict(X)
            mae = np.mean(np.abs(y - y_pred))
            rmse = np.sqrt(np.mean((y - y_pred)**2))
            mape = np.mean(np.abs((y - y_pred) / (y + 1))) * 100
            r2 = 1 - (np.sum((y - y_pred)**2) / np.sum((y - y.mean())**2))
            
            metrics = {'mae': mae, 'rmse': rmse, 'mape': mape, 'r2': r2, 'samples': len(order_data)}
        
        return model, metrics
    
    def train_all_models(self, df: pd.DataFrame, df_features: pd.DataFrame, 
                        feature_cols: List[str], specs: List[str] = None):
        """
        Train order classifier and quantity regressor for all specs
        
        Args:
            df: Original dataframe
            df_features: Feature-engineered dataframe
            feature_cols: List of feature columns
            specs: List of specs to train (None = all)
        """
        print("\n" + "="*80)
        print("TRAINING ML ORDER MODELS")
        print("="*80)
        
        # Prepare training data
        training_data = self.prepare_training_data(df, df_features)
        
        # Filter feature columns (remove non-numeric)
        valid_features = [col for col in feature_cols if col in training_data.columns 
                         and training_data[col].dtype in ['int64', 'float64']]
        self.feature_cols = valid_features
        
        if specs is None:
            specs = training_data['Code'].unique()
        
        print(f"\nTraining models for {len(specs)} specs...")
        print(f"Features: {len(self.feature_cols)}")
        
        classifier_success = 0
        regressor_success = 0
        
        for i, spec in enumerate(specs, 1):
            if i % 10 == 0:
                print(f"  Progress: {i}/{len(specs)} specs...")
            
            # Train classifier
            classifier, clf_metrics = self.train_order_classifier(
                training_data, self.feature_cols, spec
            )
            if classifier is not None and 'error' not in clf_metrics:
                self.order_classifiers[spec] = classifier
                classifier_success += 1
            
            # Train regressor
            regressor, reg_metrics = self.train_quantity_regressor(
                training_data, self.feature_cols, spec
            )
            if regressor is not None and 'error' not in reg_metrics:
                self.quantity_regressors[spec] = regressor
                regressor_success += 1
        
        print(f"\n✅ Training completed:")
        print(f"  Classifiers trained: {classifier_success}/{len(specs)}")
        print(f"  Regressors trained: {regressor_success}/{len(specs)}")
        
        # Train global quantity model
        print("\n" + "="*80)
        print("TRAINING GLOBAL QUANTITY MODEL")
        print("="*80)
        
        global_model, global_metrics = self.train_global_quantity_model(
            training_data, self.feature_cols
        )
        
        if global_model is not None and 'error' not in global_metrics:
            self.global_quantity_model = global_model
            print(f"\n✅ Global quantity model trained successfully!")
            print(f"  Training samples: {global_metrics['samples']}")
        else:
            print(f"\n⚠️  Global quantity model training failed")
            self.global_quantity_model = None
    
    def predict_orders(self, df: pd.DataFrame, df_features: pd.DataFrame,
                      specs: List[str] = None) -> pd.DataFrame:
        """
        Predict orders using ML models
        
        Args:
            df: Original dataframe
            df_features: Feature-engineered dataframe
            specs: List of specs to predict (None = all)
            
        Returns:
            DataFrame with predictions
        """
        print("\n" + "="*80)
        print("GENERATING ML ORDER PREDICTIONS")
        print("="*80)
        
        if specs is None:
            specs = list(self.order_classifiers.keys())
        
        predictions = []
        
        for spec in specs:
            # Get latest data for spec
            spec_data = df_features[df_features['Code'] == spec].tail(1)
            
            if len(spec_data) == 0:
                continue
            
            # Add business features
            spec_data_copy = spec_data.copy()
            original_data = df[df['Code'] == spec].tail(1)
            
            if len(original_data) > 0:
                current_stock = original_data['Stock'].values[0]
                current_scrap = original_data['Scrap'].values[0]
                
                # Calculate business features
                consumption_leadtime = current_scrap / 4 * 5.5
                stock_at_delivery = current_stock - consumption_leadtime
                coverage_at_delivery = stock_at_delivery / (current_scrap + 1)
                
                spec_data_copy['consumption_leadtime'] = consumption_leadtime
                spec_data_copy['stock_at_delivery'] = stock_at_delivery
                spec_data_copy['coverage_at_delivery'] = coverage_at_delivery
                spec_data_copy['stockout_risk'] = 1 if stock_at_delivery < 0 else 0
                spec_data_copy['low_coverage'] = 1 if coverage_at_delivery < 1.0 else 0
                spec_data_copy['urgency_score'] = min(100, (current_scrap / (current_stock + 1)) * 100)
            
            # Get features (include business features if available)
            business_features = ['consumption_leadtime', 'stock_at_delivery', 'coverage_at_delivery',
                                'stockout_risk', 'low_coverage', 'urgency_score']
            extended_features = self.feature_cols + [f for f in business_features if f in spec_data_copy.columns]
            X = spec_data_copy[extended_features]
            
            # Predict scrap (if predictor available)
            if self.scrap_predictor and spec in self.scrap_predictor.models:
                try:
                    predicted_scrap = self.scrap_predictor.predict_spec(spec, X)[0]
                except:
                    # Fallback to current scrap if prediction fails
                    original_data = df[df['Code'] == spec].tail(1)
                    predicted_scrap = original_data['Scrap'].values[0] if len(original_data) > 0 else 0
            else:
                original_data = df[df['Code'] == spec].tail(1)
                predicted_scrap = original_data['Scrap'].values[0] if len(original_data) > 0 else 0
            
            # Predict if should order (use lower threshold to be less conservative)
            should_order = False
            order_prob = 0.0
            if spec in self.order_classifiers:
                order_prob = self.order_classifiers[spec].predict_proba(X)[0][1]
                # Lower threshold from 0.5 to 0.4 to catch more specs
                should_order = order_prob >= 0.4
            
            # Predict quantity if should order
            order_quantity = 0
            if should_order:
                # Try per-spec regressor first (use original features only, not business features)
                if spec in self.quantity_regressors:
                    X_original = spec_data[self.feature_cols]  # Original features only
                    order_quantity = max(0, self.quantity_regressors[spec].predict(X_original)[0])
                # Fallback to global model
                elif self.global_quantity_model is not None and self.spec_encoder is not None:
                    try:
                        # Add spec encoding
                        spec_encoded = self.spec_encoder.transform([spec])[0]
                        X_with_spec = X.copy()
                        X_with_spec['spec_encoded'] = spec_encoded
                        order_quantity = max(0, self.global_quantity_model.predict(X_with_spec)[0])
                    except:
                        # If spec not in encoder, use average
                        order_quantity = 0
            
            # Get additional info
            original_data = df[df['Code'] == spec].tail(1).iloc[0]
            
            predictions.append({
                'spec': spec,
                'predicted_scrap': predicted_scrap,
                'should_order': should_order,
                'order_probability': order_prob,
                'predicted_quantity': order_quantity,
                'current_stock': original_data['Stock'],
                'maker': original_data.get('Maker', 'Unknown')
            })
        
        predictions_df = pd.DataFrame(predictions)
        
        # Filter to only specs that should order
        orders_df = predictions_df[predictions_df['should_order'] == True].copy()
        
        print(f"\nPredictions completed:")
        print(f"  Total specs analyzed: {len(predictions_df)}")
        print(f"  Specs recommended to order: {len(orders_df)}")
        
        return orders_df
    
    def save_models(self, path: str):
        """Save trained models"""
        import pickle
        
        models = {
            'order_classifiers': self.order_classifiers,
            'quantity_regressors': self.quantity_regressors,
            'feature_cols': self.feature_cols
        }
        
        with open(path, 'wb') as f:
            pickle.dump(models, f)
        
        print(f"Models saved to: {path}")
    
    def load_models(self, path: str):
        """Load trained models"""
        import pickle
        
        with open(path, 'rb') as f:
            models = pickle.load(f)
        
        self.order_classifiers = models['order_classifiers']
        self.quantity_regressors = models['quantity_regressors']
        self.feature_cols = models['feature_cols']
        
        print(f"Models loaded from: {path}")
        print(f"  Classifiers: {len(self.order_classifiers)}")
        print(f"  Regressors: {len(self.quantity_regressors)}")
