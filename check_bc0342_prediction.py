"""Check BC0342 prediction specifically"""

import pandas as pd
from src.data_preprocessing import DataPreprocessor
from src.feature_engineering import FeatureEngineer
from src.model_training import BladderPredictor
from src.order_recommender import OrderRecommender
from src.constraint_optimizer import ConstraintOptimizer

# Load data
preprocessor = DataPreprocessor('Bladder Machine Learning - Complete.csv')
df = preprocessor.preprocess()

# Feature engineering
engineer = FeatureEngineer(df)
df_features = engineer.engineer_features()
feature_cols = engineer.get_feature_columns()

# Train model
predictor = BladderPredictor()
predictor.train_all_specs(df_features, feature_cols, ['BC0342'], engineer=engineer)

# Generate recommendation
optimizer = ConstraintOptimizer()
recommender = OrderRecommender(predictor, optimizer)

orders_df, summary = recommender.generate_order_recommendations(
    df,
    df_features,
    feature_cols,
    specs=['BC0342'],
    include_safety_stock=True
)

print("\n" + "="*80)
print("BC0342 PREDICTION RESULT")
print("="*80)

if len(orders_df) > 0:
    row = orders_df.iloc[0]
    print(f"\n✅ BC0342 WILL BE ORDERED:")
    print(f"  Predicted Scrap: {row['predicted_scrap']:.1f} EA/month")
    print(f"  Current Stock: {row['current_stock']:.0f} EA")
    print(f"  Order Quantity: {row['total_ea_ordered']:.0f} EA")
    print(f"  Order Boxes: {row['total_boxes_ordered']:.0f} boxes")
else:
    print("\n❌ BC0342 NOT RECOMMENDED")
    print("\nChecking why...")
    
    # Get BC0342 data
    bc_data = df[df['Code'] == 'BC0342'].sort_values(['Year', 'Month'])
    latest = bc_data.iloc[-1]
    
    print(f"  Current Stock: {latest['Stock']:.0f} EA")
    print(f"  Recent Scrap: {bc_data.tail(6)['Scrap'].mean():.1f} EA/month")
    
    # Try to predict
    if 'BC0342' in predictor.models:
        spec_features = df_features[df_features['Code'] == 'BC0342'].tail(1)
        if len(spec_features) > 0:
            X = spec_features[feature_cols]
            pred = predictor.models['BC0342'].predict(X)[0]
            print(f"  Model Prediction: {pred:.1f} EA/month")
            
            if pred < 10:
                print(f"  ⚠️ Prediction < 10 EA/month threshold!")

